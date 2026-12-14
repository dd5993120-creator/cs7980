# Session 5, part D: the main measurements on newer open models, one fresh kernel per model,
# sent after colab/remote_steps.py, session3.py, session4.py, hold.py and session5.py (uses
# their globals: log, logged, OUT, WORK, _papers, _eval_papers, _variants, meta_step, pack).
# Per model, all with outputs under /content/outputs/s5n_<tag>_*:
#   the paper's chat prompt and bib3, one greedy answer per paper (9,105 papers);
#   the same two with session 5's fake and paraphrased titles (written by Qwen3-32B in part A);
#   the L1 multiple choice (session 1's real-team items with their controls), and with the
#   fake titles.
# Before loading, the weights of other models are deleted from the RAM disk (/dev/shm/hf), which
# holds one 60 GB model at a time.
# 2026-12-06: also raw bib3 on Gemma 4's pretrained checkpoint (google/gemma-4-31B, tag gemma4base),
# after bos_check(), since the instruction-tuned checkpoint does not continue raw BibTeX text.
# 2026-12-07: also the listing (list3) and BibTeX without examples (bib0) on the pretrained checkpoint (own
# titles), to separate the BibTeX format from the checkpoint.

NEW_MODELS = {"gemma4": "google/gemma-4-31B-it", "qwen38": "Qwen/Qwen3.8-27B", "gemma4base": "google/gemma-4-31B"}


def free_shm_except(model_id: str):
    import glob
    import shutil
    keep = "models--" + model_id.replace("/", "--")
    for d in glob.glob("/dev/shm/hf/hub/models--*"):
        if not d.endswith(keep):
            shutil.rmtree(d, ignore_errors=True)
            log(f"deleted {d}")


@logged
def load_new(model_id: str, utilization: float = 0.88, precision: str = "bf16", max_len: int = 4096,
             eager: bool = False, **extra):
    """Through vLLM, text only (no image or video inputs are profiled). An FP8 checkpoint (for a
    40 GB A100) is read with its own quantization config; `precision` only labels the run."""
    global spec, llm
    os.environ.setdefault("VLLM_ENABLE_V1_MULTIPROCESSING", "0")
    from vllm import LLM

    from gts.generate import free_disk_gib, gpu_memory_gib
    spec = {"model": model_id, "dtype": "bfloat16", "max_num_seqs": 512, "gpu_memory_utilization": utilization,
            "precision": precision, "max_model_len": max_len, "gpu_gib": round(gpu_memory_gib(), 1), "enforce_eager": eager,
            "free_disk_gib": round(free_disk_gib(), 1)}
    log(f"spec {spec}")
    kw = dict(model=model_id, dtype="bfloat16", max_model_len=max_len, gpu_memory_utilization=utilization,
              max_num_seqs=512, max_num_batched_tokens=8192, enable_prefix_caching=True, seed=0)
    if eager:  # a small GPU: no torch.compile autotuning (it ran out of memory next to 20 GB of weights on an L4)
        kw["enforce_eager"] = True
    kw.update(extra)  # e.g. max_num_seqs and max_num_batched_tokens, smaller on a small GPU
    spec["engine_overrides"] = dict(extra)
    t0 = time.time()
    try:
        llm = LLM(**kw, limit_mm_per_prompt={"image": 0, "video": 0})
    except Exception as e:
        # retry only when the modality limits themselves were refused: any other failure has left the
        # first attempt's weights in GPU memory, so a second LLM in this process cannot start
        if "limit_mm" not in str(e) and "modalit" not in str(e).lower():
            raise
        log(f"text-only limits refused ({type(e).__name__}: {str(e)[:200]}); loading with defaults")
        llm = LLM(**kw)
    log(f"{model_id} loaded in {time.time() - t0:.0f}s")


@logged
def bos_check(fmt: str = "bib3"):
    """How vLLM encodes one raw prompt for the loaded model: the BOS token must come once, at the start.
    Gemma 4's instruction-tuned tokenizer adds none, and vLLM adds none for a model with a chat template,
    so gts.formats.with_bos writes it; the pretrained checkpoint has no chat template, its tokenizer adds
    the BOS, and vLLM keeps it (checked locally on 2026-12-06: 190 tokens, one BOS, for this prompt with
    either tokenizer). Raises, so that the job stops before a void run, when the count is not one."""
    from vllm import SamplingParams

    from gts.formats import build_prompt
    tok = llm.get_tokenizer()
    prompt = build_prompt({"fmt": fmt, "title": "Attention Is All You Need", "year": 2017}, tok)
    out = llm.generate([prompt], SamplingParams(max_tokens=1, temperature=0.0), use_tqdm=False)[0]
    ids = list(out.prompt_token_ids)
    bos = tok.bos_token_id
    log(f"bos check ({fmt}): BOS id {bos}, first ids {ids[:3]}, BOS count {ids.count(bos)}, {len(ids)} prompt tokens")
    if bos is not None and (ids[:1] != [bos] or ids.count(bos) != 1):
        raise RuntimeError(f"the {fmt} prompt does not start with exactly one BOS token")


def _mc_summary(name: str, items: list) -> None:
    import pandas as pd

    from gts.generate import read_chunks
    res = pd.DataFrame(read_chunks(f"{OUT}/{name}"))
    df = pd.DataFrame(items)[["item_id", "paper_id", "condition", "correct_label"]].merge(res, on="item_id")
    df["chosen"] = df["letter_logprobs"].map(lambda d: max(d, key=d.get) if d else None)
    df["correct"] = df["chosen"] == df["correct_label"]
    per_paper = df.groupby(["condition", "paper_id"])["correct"].sum()
    log(f"{name}: per-question accuracy {df.groupby('condition')['correct'].mean().round(3).to_dict()}; "
        f">=3 of 4 orders {(per_paper >= 3).groupby('condition').mean().round(3).to_dict()}; "
        f"no letter in top-20 {int(df['chosen'].isna().sum())}; first texts {res['text'].head(3).tolist()}")


@logged
def new_model_run(tag: str, parts=("own", "variants", "mc", "mc_fake"), fmts=("chat0", "bib3")):
    """The parts of part D for the loaded model. "variants" and "mc_fake" need the title variants of
    part A in /content/outputs/s5_variants_* (upload them first on another VM); they are skipped,
    with a log line, when absent. fmts limits the open-question formats of "own" and "variants"
    (2026-12-06: Gemma 4's BibTeX answers again, after the BOS fix in gts.formats.with_bos), or adds
    bib3chat (bib3 in the chat template; 2026-12-06, for Gemma 4, and for Qwen3-32B after load3 as a
    control), or list3 and bib0 for "own" (2026-12-07, Gemma 4's pretrained checkpoint). Ends with
    "S5 NEW <tag> DONE" (or "S5 NEW <tag> PART DONE (...)" when some parts were skipped or not asked for,
    with "; formats ..." when fmts is not chat0 and bib3)."""
    from gts.formats import full_answer
    from gts.generate import read_chunks, run_mc, run_prompts
    from gts.mc import read_items
    from gts.variants import KINDS
    papers = _eval_papers()
    done = []
    if "own" in parts:
        for fmt in [f for f in ("chat0", "bib3", "bib3chat", "list3", "bib0") if f in fmts]:
            t0 = time.time()
            recs = [{"record_id": f"{fmt}|own|{p['paper_id']}", "paper_id": p["paper_id"], "fmt": fmt,
                     "title": p["title"], "year": int(p["year"])} for p in papers]
            run_prompts(llm, recs, f"{OUT}/s5n_{tag}_{fmt}_greedy", mode=f"s5n_{tag}_{fmt}_greedy", n=1,
                        temperature=0.0, chunk_size=2048, log=log)
            rows = sorted(read_chunks(f"{OUT}/s5n_{tag}_{fmt}_greedy"), key=lambda r: r["record_id"])
            log(f"{tag} {fmt} greedy: {len(rows)} in {time.time() - t0:.0f}s; e.g. "
                + " | ".join(repr(full_answer(fmt, r["texts"][0])[:80]) for r in rows[:3]))
        done.append("own")
    have_variants = all(_variants(k) for k in KINDS)
    if "variants" in parts and not have_variants:
        log(f"{tag}: no title variants in {OUT}; variant answers skipped")
    elif "variants" in parts:
        for kind in KINDS:
            titles = _variants(kind)
            for fmt in [f for f in ("bib3", "chat0", "bib3chat") if f in fmts]:
                recs = [{"record_id": f"{fmt}|{kind}|{p['paper_id']}", "paper_id": p["paper_id"], "fmt": fmt,
                         "title": titles[p["paper_id"]], "year": int(p["year"])} for p in papers if p["paper_id"] in titles]
                run_prompts(llm, recs, f"{OUT}/s5n_{tag}_{kind}_{fmt}_greedy", mode=f"s5n_{tag}_{kind}_{fmt}_greedy",
                            n=1, temperature=0.0, chunk_size=2048, log=log)
            log(f"{tag} {kind} answers done")
        done.append("variants")
    items = read_items(f"{WORK}/data/mc_items/real_team.jsonl.gz")
    if "mc" in parts:
        t0 = time.time()
        run_mc(llm, items, f"{OUT}/s5n_{tag}_mc_real_team", chunk_size=6000, log=log)
        _mc_summary(f"s5n_{tag}_mc_real_team", items)
        log(f"{tag} real_team MC in {time.time() - t0:.0f}s")
        done.append("mc")
    if "mc_subset" in parts:  # for a slow GPU: the 1,023-paper control subset only, all three conditions
        subset = {it["paper_id"] for it in items if it["condition"] == "title_hidden"}
        sub_items = [it for it in items if it["paper_id"] in subset]
        t0 = time.time()
        run_mc(llm, sub_items, f"{OUT}/s5n_{tag}_mc_subset", chunk_size=4096, log=log)
        _mc_summary(f"s5n_{tag}_mc_subset", sub_items)
        log(f"{tag} subset MC ({len(subset)} papers) in {time.time() - t0:.0f}s")
        done.append("mc_subset")
    if "mc_fake" in parts and not have_variants:
        log(f"{tag}: no title variants; fake-title MC skipped")
    elif "mc_fake" in parts:
        titles = _variants("fake")
        fake = [it | {"item_id": it["item_id"].replace("|standard|", "|title_fake|"), "condition": "title_fake",
                      "title": titles[it["paper_id"]]}
                for it in items if it["condition"] == "standard" and it["paper_id"] in titles]
        run_mc(llm, fake, f"{OUT}/s5n_{tag}_mc_fake", chunk_size=6000, log=log)
        _mc_summary(f"s5n_{tag}_mc_fake", fake)
        done.append("mc_fake")
    if "mc_fake_subset" in parts and have_variants:  # for a slow GPU: the control subset only
        titles = _variants("fake")
        subset = {it["paper_id"] for it in items if it["condition"] == "title_hidden"}
        fake = [it | {"item_id": it["item_id"].replace("|standard|", "|title_fake|"), "condition": "title_fake",
                      "title": titles[it["paper_id"]]}
                for it in items if it["condition"] == "standard" and it["paper_id"] in titles and it["paper_id"] in subset]
        run_mc(llm, fake, f"{OUT}/s5n_{tag}_mc_fake", chunk_size=4096, log=log)
        _mc_summary(f"s5n_{tag}_mc_fake", fake)
        done.append("mc_fake_subset")
    both = tuple(fmts) == ("chat0", "bib3")
    meta_step({"session": "5-new-model", "tag": tag, "parts_done": done, "formats": list(fmts),
               "gpu_memory_utilization": spec["gpu_memory_utilization"]})
    if os.path.exists(f"{OUT}/run_meta.json"):
        os.replace(f"{OUT}/run_meta.json",
                   f"{OUT}/run_meta_{tag}_{'-'.join(done)}{'' if both else '_' + '-'.join(fmts)}.json")
    full = set(done) == {"own", "variants", "mc", "mc_fake"} and both
    log(f"S5 NEW {tag} DONE" if full else
        f"S5 NEW {tag} PART DONE ({', '.join(done)}{'' if both else '; formats ' + ', '.join(fmts)})")


log("session5_new loaded")
