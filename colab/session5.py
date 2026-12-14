# Session 5, sent after colab/remote_steps.py, session3.py, session4.py and hold.py (uses their
# globals: llm, spec, log, logged, OUT, WORK, _papers, meta_step, pack). Deeper checks on
# Qwen3-32B, all with outputs under /content/outputs/s5_*:
#   A. title variants (gts.variants): the model writes a fake title on the same topic and a
#      paraphrase of each title; then bib3 and chat greedy answers, and the L1 multiple choice
#      (the real-team options of session 1), with each variant in place of the title
#   B. decomposed generation (gts.decompose): 50 first-author samples in BibTeX, the
#      authors-to-title score of each candidate, and greedy continuations of the author field
#      from the top three candidates and from the true first author
# Usage: append one call line, e.g. "session5_qwen()", and send with colab exec -f, keeping the
# client connected (remote_steps.py explains why).


def refresh_bundle():
    """Unpack a newly uploaded /content/gts_bundle.zip and drop the cached gts modules, so the
    next import reads the new code (functions import gts inside their bodies)."""
    import shutil
    import zipfile
    shutil.rmtree(WORK, ignore_errors=True)
    zipfile.ZipFile("/content/gts_bundle.zip").extractall(WORK)
    for m in [m for m in sys.modules if m == "gts" or m.startswith("gts.")]:
        del sys.modules[m]
    log("bundle refreshed")


def _eval_papers():
    """Every paper but the three few-shot examples."""
    from gts.formats import FEWSHOT
    few = {e["paper_id"] for e in FEWSHOT}
    return [p for p in _papers() if p["paper_id"] not in few]


@logged
def variants_step(chunk_size: int = 2048):
    """A fake same-topic title and a paraphrase for every paper, written by the model itself."""
    from pathlib import Path

    from vllm import SamplingParams

    from gts.generate import _chunks, _write_chunk
    from gts.prompts import chat_prompt
    from gts.variants import KINDS, VARIANT_SYSTEM, clean_title, variant_user_text
    tok = llm.get_tokenizer()
    papers = _papers()
    for kind in KINDS:
        t0 = time.time()
        for idx, chunk in _chunks(papers, chunk_size):
            dest = Path(f"{OUT}/s5_variants_{kind}/chunk_{idx:03d}.jsonl.gz")
            if dest.exists():
                continue
            prompts = [chat_prompt(tok, variant_user_text(kind, p["title"], p["year"], p["field"]), VARIANT_SYSTEM)
                       for p in chunk]
            outs = llm.generate(prompts, SamplingParams(n=1, temperature=0.0, max_tokens=96), use_tqdm=False)
            _write_chunk([{"paper_id": p["paper_id"], "kind": kind, "raw": o.outputs[0].text,
                           "title": clean_title(o.outputs[0].text)} for p, o in zip(chunk, outs)], dest)
        rows = _variant_rows(kind)
        log(f"variants {kind}: {len(rows)} titles in {time.time() - t0:.0f}s; empty {sum(not r['title'] for r in rows)}")
        for r in rows[:4]:
            log(f"[{kind}] {r['title'][:120]!r}")


def _variant_rows(kind: str) -> list:
    from gts.generate import read_chunks
    return read_chunks(f"{OUT}/s5_variants_{kind}")


def _variants(kind: str) -> dict:
    return {r["paper_id"]: r["title"] for r in _variant_rows(kind) if r["title"]}


@logged
def variant_answers_step():
    """bib3 and chat (the paper's prompt) greedy answers with each variant as the title."""
    from gts.generate import run_prompts
    from gts.variants import KINDS
    papers = _eval_papers()
    for kind in KINDS:
        titles = _variants(kind)
        for fmt in ("bib3", "chat0"):
            t0 = time.time()
            recs = [{"record_id": f"{fmt}|{kind}|{p['paper_id']}", "paper_id": p["paper_id"], "fmt": fmt,
                     "title": titles[p["paper_id"]], "year": int(p["year"])}
                    for p in papers if p["paper_id"] in titles]
            run_prompts(llm, recs, f"{OUT}/s5_{kind}_{fmt}_greedy", mode=f"s5_{kind}_{fmt}_greedy", n=1,
                        temperature=0.0, chunk_size=2048, log=log)
            log(f"{kind} {fmt} greedy: {len(recs)} records in {time.time() - t0:.0f}s")


@logged
def variant_mc_step(chunk_size: int = 6000):
    """The L1 multiple choice (session 1's real-team items, standard condition) with each variant
    as the title: does the model still pick the true team for a paper that does not exist?"""
    from gts.generate import run_mc
    from gts.mc import read_items
    from gts.variants import KINDS
    items = [it for it in read_items(f"{WORK}/data/mc_items/real_team.jsonl.gz") if it["condition"] == "standard"]
    for kind in KINDS:
        titles = _variants(kind)
        t0 = time.time()
        vitems = [it | {"item_id": it["item_id"].replace("|standard|", f"|title_{kind}|"),
                        "condition": f"title_{kind}", "title": titles[it["paper_id"]]}
                  for it in items if it["paper_id"] in titles]
        run_mc(llm, vitems, f"{OUT}/s5_mc_{kind}", chunk_size=chunk_size, log=log)
        log(f"mc title_{kind}: {len(vitems)} items in {time.time() - t0:.0f}s")


@logged
def first_author_step(n_samples: int = 50, chunk_size: int = 512):
    """50 samples of the first author alone (bib3f), at T=1 without truncation."""
    from gts.generate import run_prompts
    recs = [{"record_id": f"bib3f|{p['paper_id']}", "paper_id": p["paper_id"], "fmt": "bib3f",
             "title": p["title"], "year": int(p["year"])} for p in _eval_papers()]
    t0 = time.time()
    run_prompts(llm, recs, f"{OUT}/s5_first_samples", mode="s5_bib3f_samples", n=n_samples, temperature=1.0,
                chunk_size=chunk_size, log=log, max_tokens=32)
    log(f"first-author samples: {len(recs)} papers in {time.time() - t0:.0f}s")


def _first_pools() -> dict:
    from gts.decompose import first_author_pool, label_pool
    from gts.generate import read_chunks
    gt = {p["paper_id"]: p["gt_str"] for p in _papers()}
    return {r["paper_id"]: label_pool(first_author_pool(r["texts"]), gt[r["paper_id"]])
            for r in read_chunks(f"{OUT}/s5_first_samples")}


@logged
def first_author_score_step(chunk_size: int = 20000):
    """Authors-to-title log-probabilities for each paper's first-author candidates."""
    from gts.decompose import score_records
    from gts.generate import run_score
    pools = _first_pools()
    papers = {p["paper_id"]: p for p in _papers()}
    n = max(len(pools), 1)
    log(f"first-author pools of {len(pools)} papers: top candidate a true author {sum(bool(v) and v[0]['is_true'] for v in pools.values()) / n:.1%}, "
        f"the true first author {sum(bool(v) and v[0]['is_first'] for v in pools.values()) / n:.1%}; "
        f"a true author among the top 3 {sum(any(c['is_true'] for c in v[:3]) for v in pools.values()) / n:.1%}")
    records = [r for pid, pool in sorted(pools.items()) for r in score_records(papers[pid], pool)]
    t0 = time.time()
    run_score(llm, records, f"{OUT}/s5_first_score", chunk_size=chunk_size, log=log)
    log(f"first-author scores: {len(records)} records in {time.time() - t0:.0f}s")


@logged
def continuation_step(chunk_size: int = 4096):
    """Greedy continuations of the author field from the top three first-author candidates and
    from the true first author (the cue, a measurement)."""
    from gts.decompose import continuation_records
    from gts.formats import bibtex_name
    from gts.generate import run_prompts
    from gts.matching import gt_names
    pools = _first_pools()
    papers = {p["paper_id"]: p for p in _papers()}
    recs = []
    for pid, pool in sorted(pools.items()):
        gts = gt_names(papers[pid]["gt_str"])
        recs += continuation_records(papers[pid], pool, cue=bibtex_name(gts[0]) if gts else None)
    t0 = time.time()
    run_prompts(llm, recs, f"{OUT}/s5_cont_greedy", mode="s5_cont_greedy", n=1, temperature=0.0,
                chunk_size=chunk_size, log=log)
    log(f"continuations: {len(recs)} records in {time.time() - t0:.0f}s")


@logged
def session5_qwen_b():
    """Part B: first-author samples, their scores and the continuations."""
    first_author_step()
    first_author_score_step()
    continuation_step()
    log("S5 QWEN B DONE")


@logged
def session5_qwen_a():
    """Part A: the title variants (the chunks already in OUT, uploaded from an earlier VM, are kept,
    so that every model answers the same titles), the answers and the MC."""
    variants_step()
    variant_answers_step()
    variant_mc_step()
    log("S5 QWEN A DONE")


@logged
def session5_bib3x(chunk_size: int = 2048):
    """bib3's greedy answer on every paper with other example papers (gts.formats.FEWSHOT_ALT: three sets
    of three, drawn at random under the original rules), and with the original examples again (bib3x0, a
    control for run-to-run noise): does the BibTeX result depend on which three examples are shown?
    About 7 minutes per set on G4."""
    import time

    from gts.formats import FEWSHOT_ALT
    from gts.generate import run_prompts
    papers = _eval_papers()
    for fmt in ("bib3", *FEWSHOT_ALT):
        tag = "bib3x0" if fmt == "bib3" else fmt
        t0 = time.time()
        recs = [{"record_id": f"{tag}|{p['paper_id']}", "paper_id": p["paper_id"], "fmt": fmt,
                 "title": p["title"], "year": int(p["year"])} for p in papers]
        run_prompts(llm, recs, f"{OUT}/s5_{tag}_greedy", mode=f"s5_{tag}_greedy", n=1, temperature=0.0,
                    chunk_size=chunk_size, log=log)
        log(f"{tag} greedy: {len(recs)} in {time.time() - t0:.0f}s")
    meta_step({"session": "5-bib3x", "formats": {"bib3x0": "bib3 (the original examples)"} | {
                   f: [e["paper_id"] for e in ex] for f, ex in FEWSHOT_ALT.items()},
               "greedy": {"n": 1, "temperature": 0.0}, "max_new_tokens": 96,
               "gpu_memory_utilization": spec["gpu_memory_utilization"]})
    if os.path.exists(f"{OUT}/run_meta.json"):
        os.replace(f"{OUT}/run_meta.json", f"{OUT}/run_meta_bib3x.json")
    log("S5 BIB3X DONE")


@logged
def session5_qwen():
    """Parts A and B with vLLM (about an hour on G4), then the metadata and an archive."""
    variants_step()
    variant_answers_step()
    first_author_step()
    first_author_score_step()
    continuation_step()
    variant_mc_step()
    meta_step({"session": 5,
               "variants": {"kinds": ["fake", "para"], "writer": "the model itself, chat, thinking off, greedy",
                            "answers": ["bib3 greedy", "chat0 greedy"], "mc": "real_team standard items, title replaced"},
               "decompose": {"first_author_samples": {"fmt": "bib3f", "n": 50, "temperature": 1.0, "top_p": 1.0,
                                                      "max_new_tokens": 32},
                             "score": "authors-to-title of each first-author candidate (top 10)",
                             "continuations": "greedy bib3 from the top 3 candidates and from the true first author"},
               "gpu_memory_utilization": spec["gpu_memory_utilization"]})
    pack("outputs_s5.tar.gz")
    log("S5 QWEN DONE")


log("session5 loaded")
