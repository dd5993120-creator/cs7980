# Session 5, part C, in a fresh kernel (colab restart-kernel after the vLLM steps), sent after
# colab/remote_steps.py (uses log, logged, OUT, WORK). Does the model's hidden state mark which of
# its own sampled names are true authors?
#   probe_features_step()  Qwen3-32B in bf16 through transformers; for every top-10 candidate of
#                          the 50 ordinary samples (data/mc_items/s5_probe_cands.jsonl.gz), the
#                          paper's prompt with the candidate as the first name of the answer; the
#                          residual stream at the name's last token, at eight depths, to
#                          /content/probe/L<k>.npy (float32). On a GPU too small for the weights
#                          (a 40 GB A100) the later layers stay in CPU RAM: the same computation, slower
#   probe_fit_step()       per depth, an L2 logistic regression on the tune papers' own-title
#                          candidates; out-of-fold scores for tune (5 folds by paper), scores
#                          from the full tune fit for test and for the title-swapped control
import os
import subprocess
import sys
from collections import Counter

if os.path.isdir("/dev/shm/hf"):  # the weights vLLM downloaded; remote_steps.py only picks
    os.environ["HF_HOME"] = "/dev/shm/hf"  # /dev/shm when it still has room for them

PROBE_MODEL = "Qwen/Qwen3-32B"
PROBE_LAYERS = (8, 16, 24, 32, 40, 48, 56, 64)  # hidden_states index: 0 embeddings, 64 final norm
PROBE_DIR = "/content/probe"


def _mem_available_gib() -> float:
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 2**20
    return 0.0


def _batches(order, ids, batch_size: int, max_tokens: int):
    """Consecutive records of `order` (sorted by length, so the last one sets the padded width) in
    batches of at most batch_size records and max_tokens padded tokens."""
    batch = []
    for i in order:
        if batch and (len(batch) == batch_size or (len(batch) + 1) * len(ids[i]) > max_tokens):
            yield batch
            batch = []
        batch.append(i)
    if batch:
        yield batch


@logged
def probe_features_step(batch_size: int = 96, block: int = 6144, name: str = "s5_probe_cands",
                        max_tokens: int = 1 << 30, gpu_keep_gib: float | None = None):
    """The residual stream is read with forward hooks on the decoder layers L-1 (hidden_states[L]
    of output_hidden_states, identical, checked on a small Qwen3) and from last_hidden_state for
    L = 64, so no other layer's states are kept. When the bf16 weights (61 GiB) do not fit the GPU
    with room to spare, the later layers stay in CPU RAM and accelerate copies them in for every
    forward pass: gpu_keep_gib (default GPU memory - 12 GiB) stays on the GPU, batches hold at most
    16,384 padded tokens, and RAM that cannot hold the rest spills to /content/probe_offload."""
    import numpy as np
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from gts.generate import gpu_memory_gib
    from gts.mc import read_items
    from gts.prompts import open_prompt
    os.makedirs(PROBE_DIR, exist_ok=True)
    recs = read_items(f"{WORK}/data/mc_items/{name}.jsonl.gz")
    tok = AutoTokenizer.from_pretrained(PROBE_MODEL)
    gpu = gpu_memory_gib()
    offload = gpu < 75
    place = {"device_map": "cuda"}
    if offload:
        try:
            import accelerate  # noqa: F401
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "accelerate"])
        keep, ram = gpu_keep_gib or gpu - 12, _mem_available_gib()
        place = {"device_map": "auto", "max_memory": {0: f"{keep:.0f}GiB", "cpu": f"{max(ram - 8, 1):.0f}GiB"},
                 "offload_folder": "/content/probe_offload"}
        batch_size, max_tokens = max(batch_size, 512), min(max_tokens, 16384)
        log(f"offload: {gpu:.1f} GiB GPU, {ram:.0f} GiB RAM available; {keep:.0f} GiB of weights on the GPU, "
            f"batches of at most {max_tokens} tokens")
    t0 = time.time()
    model = None
    tries = [{"dtype": torch.bfloat16, **place}, {"torch_dtype": torch.bfloat16, **place}]
    if offload:  # in case a transformers version refuses offload_folder
        tries.append({"dtype": torch.bfloat16, **{k: v for k, v in place.items() if k != "offload_folder"}})
    for kw in tries:
        try:
            model = AutoModelForCausalLM.from_pretrained(PROBE_MODEL, **kw)
            break
        except (TypeError, ValueError, ImportError) as e:  # an older transformers, or no accelerate
            log(f"loading with {sorted(kw)} failed: {type(e).__name__}: {str(e)[:200]}")
    if model is None and not offload:
        model = AutoModelForCausalLM.from_pretrained(PROBE_MODEL, dtype=torch.bfloat16).cuda()
    model.eval()
    if offload:
        where = Counter(str(v) for v in getattr(model, "hf_device_map", {}).values())
        log(f"device map (modules per device): {dict(where)}")
    log(f"probe model loaded in {time.time() - t0:.0f}s; {len(recs)} records")
    ids = [tok.encode(open_prompt(tok, r["title"], r["year"]) + r["name"], add_special_tokens=False) for r in recs]
    order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
    hidden = model.config.hidden_size
    layers = model.model.layers
    cap = {}

    def keep_state(L):
        def hook(module, args, output):
            h = output[0] if isinstance(output, tuple) else output
            cap[L] = h[cap["rows"], cap["last"]].float().cpu().numpy()
        return hook
    handles = [layers[L - 1].register_forward_hook(keep_state(L)) for L in PROBE_LAYERS if L < len(layers)]
    mode = "r+" if os.path.exists(f"{PROBE_DIR}/L{PROBE_LAYERS[0]}.npy") else "w+"
    mats = {L: np.lib.format.open_memmap(f"{PROBE_DIR}/L{L}.npy", mode=mode, dtype=np.float32,
                                         shape=(len(recs), hidden)) for L in PROBE_LAYERS}
    done_path = f"{PROBE_DIR}/done_blocks.txt"
    done = set(open(done_path).read().split()) if os.path.exists(done_path) else set()
    pad = tok.pad_token_id if tok.pad_token_id is not None else 0
    t0, n_tok = time.time(), 0
    for b0 in range(0, len(order), block):
        if str(b0) in done:
            continue
        idx_block = order[b0:b0 + block]
        for batch in _batches(idx_block, ids, batch_size, max_tokens):
            width = max(len(ids[i]) for i in batch)
            inp = torch.full((len(batch), width), pad, dtype=torch.long)
            att = torch.zeros((len(batch), width), dtype=torch.long)
            for j, i in enumerate(batch):
                inp[j, :len(ids[i])] = torch.tensor(ids[i])
                att[j, :len(ids[i])] = 1
            cap["rows"], cap["last"] = torch.arange(len(batch), device="cuda"), (att.sum(1) - 1).cuda()
            with torch.no_grad():
                out = model.model(input_ids=inp.cuda(), attention_mask=att.cuda(), use_cache=False)
            for L in PROBE_LAYERS:
                mats[L][batch] = (cap[L] if L < len(layers) else
                                  out.last_hidden_state[cap["rows"], cap["last"]].float().cpu().numpy())
            n_tok += int(att.sum())
            del out
        for m in mats.values():
            m.flush()
        with open(done_path, "a") as f:
            f.write(f"{b0}\n")
        log(f"[probe] {min(b0 + block, len(order))}/{len(order)} records, {n_tok / (time.time() - t0):,.0f} tok/s")
    with open(f"{PROBE_DIR}/records.json", "w") as f:
        json.dump([{k: r[k] for k in ("record_id", "paper_id", "rank", "condition", "split", "is_true", "count")}
                   for r in recs], f)
    for h in handles:
        h.remove()
    del model
    torch.cuda.empty_cache()
    log("probe features done")


def _pairwise_auc(paper_ids, y, s) -> float:
    """Pooled within-paper AUC: share of (true, false) pairs of one paper ranked right (ties half)."""
    import numpy as np
    from collections import defaultdict
    groups = defaultdict(list)
    for i, p in enumerate(paper_ids):
        groups[p].append(i)
    good = total = 0.0
    for g in groups.values():
        yt, st = y[g], s[g]
        pos, neg = st[yt == 1], st[yt == 0]
        if len(pos) and len(neg):
            diff = pos[:, None] - neg[None, :]
            good += (diff > 0).sum() + 0.5 * (diff == 0).sum()
            total += diff.size
    return good / total if total else float("nan")


def _fit_lr(X, y, lam: float, iters: int = 100):
    import torch
    import torch.nn.functional as F
    w = torch.zeros(X.shape[1], device=X.device, requires_grad=True)
    b = torch.zeros(1, device=X.device, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], lr=1.0, max_iter=iters, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(X @ w + b, y) + lam * (w * w).sum()
        loss.backward()
        return loss
    opt.step(closure)
    return w.detach(), b.detach()


@logged
def probe_fit_step(lams=(1e-4, 1e-3, 1e-2, 1e-1), folds: int = 5):
    import numpy as np
    import torch
    import torch.nn.functional as F

    from gts.generate import _write_chunk
    recs = json.load(open(f"{PROBE_DIR}/records.json"))
    pid = np.array([r["paper_id"] for r in recs])
    y_all = np.array([float(r["is_true"]) for r in recs], dtype=np.float32)
    own = np.array([r["condition"] == "own" for r in recs])
    tune = own & np.array([r["split"] == "tune" for r in recs])
    test = own & np.array([r["split"] == "test" for r in recs])
    tune_papers = np.array(sorted(set(pid[tune])))
    rng = np.random.default_rng(0)
    fold_of = dict(zip(tune_papers, rng.permutation(len(tune_papers)) % folds))
    fold = np.array([fold_of.get(p, -1) for p in pid])
    scores = {r["record_id"]: {} for r in recs}
    dev = "cuda" if torch.cuda.is_available() else "cpu"

    def M(mask):  # a numpy mask as a bool tensor on the GPU
        return torch.tensor(mask, device=dev)
    for L in PROBE_LAYERS:
        t0 = time.time()
        X_np = np.load(f"{PROBE_DIR}/L{L}.npy", mmap_mode="r")
        X = torch.tensor(np.asarray(X_np), dtype=torch.float32, device=dev)
        mu = X[M(tune)].mean(0)
        sd = X[M(tune)].std(0) + 1e-4
        X = (X - mu) / sd
        y = torch.tensor(y_all, device=dev)
        # the penalty: held-out log loss on one fold of tune papers
        tr, va = tune & (fold != 0), tune & (fold == 0)
        losses = {}
        for lam in lams:
            w, b = _fit_lr(X[M(tr)], y[M(tr)], lam)
            z = X[M(va)] @ w + b
            losses[lam] = float(F.binary_cross_entropy_with_logits(z, y[M(va)]))
        lam = min(losses, key=losses.get)
        s = np.full(len(recs), np.nan, dtype=np.float32)
        for k in range(folds):  # out-of-fold scores for tune
            w, b = _fit_lr(X[M(tune & (fold != k))], y[M(tune & (fold != k))], lam)
            m = tune & (fold == k)
            s[m] = (X[M(m)] @ w + b).cpu().numpy()
        w, b = _fit_lr(X[M(tune)], y[M(tune)], lam)  # full tune fit for the rest
        rest = ~tune
        s[rest] = (X[M(rest)] @ w + b).cpu().numpy()
        for r, v in zip(recs, s):
            scores[r["record_id"]][f"L{L}"] = float(v)
        swap = np.array([r["condition"] == "swap" for r in recs])
        log(f"[probe L{L}] lambda {lam:g} (val log loss {losses[lam]:.4f}); within-paper AUC: tune oof "
            f"{_pairwise_auc(pid[tune], y_all[tune], s[tune]):.3f}, test {_pairwise_auc(pid[test], y_all[test], s[test]):.3f}, "
            f"title swapped {_pairwise_auc(pid[swap], y_all[swap], s[swap]):.3f}; {time.time() - t0:.0f}s")
        del X
        torch.cuda.empty_cache()
    rows = [{"record_id": r["record_id"], "paper_id": r["paper_id"], "rank": r["rank"], "condition": r["condition"],
             "scores": scores[r["record_id"]]} for r in recs]
    from pathlib import Path
    _write_chunk(rows, Path(f"{OUT}/s5_probe_scores/chunk_000.jsonl.gz"))
    log(f"probe scores written for {len(rows)} records")


@logged
def session5_probe():
    probe_features_step()
    probe_fit_step()
    pack("outputs_s5_probe.tar.gz")
    log("S5 PROBE DONE")


log("session5_probe loaded")
