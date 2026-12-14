# Session 4, sent after colab/remote_steps.py (uses its globals: llm, log, logged, OUT, WORK,
# meta_step, pack). How the open question is put to the model: few-shot chat, a paper-listing
# format, BibTeX entries, and answers started with one name (the selector's top candidate, or
# the true first author as a cue). Items come from tools/build_session4_items.py: gen4_<arm>
# for the 1,023-paper control subset, gen4all_<arm> for every paper.
# Usage: append one call line, e.g. "gen4_peek()", and send with colab exec -f, keeping the
# client connected (remote_steps.py explains why).
#
# What ran on 2026-11-18 (G4, vLLM 0.32.0): gen4_peek(), then session4_main(), then
# session4_bib3() (the peek showed bib0's greedy answers to be mostly "<NAME>" placeholders,
# so bib0 got greedy answers only and bib3 was added).

GEN4_ARMS = ("chat3", "list3", "bib0", "bib3", "list3_cue", "list3_anchor", "chat0_anchor")


def _gen4_records(arm: str, stem: str = "gen4") -> list:
    from gts.mc import read_items
    return read_items(f"{WORK}/data/mc_items/{stem}_{arm}.jsonl.gz")


@logged
def gen4_peek(n: int = 6, arms=GEN4_ARMS):
    """Greedy answers for the first few records of every arm, printed to the log, to check the
    formats before the long run."""
    from vllm import SamplingParams
    from gts.formats import STOP, build_prompt, full_answer
    tok = llm.get_tokenizer()
    for arm in arms:
        recs = _gen4_records(arm)[:n]
        outs = llm.generate([build_prompt(r, tok) for r in recs],
                            [SamplingParams(n=1, temperature=0.0, max_tokens=96, stop=STOP[r["fmt"]]) for r in recs],
                            use_tqdm=False)
        for r, o in zip(recs, outs):
            text = o.outputs[0].text
            log(f"[peek {arm}] {r['title'][:50]!r} -> {text[:110]!r} => {full_answer(r['fmt'], text, r.get('prefix'))[:110]!r}")


@logged
def gen4_greedy_only(arm: str, stem: str = "gen4"):
    """Greedy answers only."""
    from gts.generate import run_prompts
    recs = _gen4_records(arm, stem)
    t0 = time.time()
    run_prompts(llm, recs, f"{OUT}/{stem}_{arm}_greedy", mode=f"gen4_{arm}_greedy", n=1, temperature=0.0,
                chunk_size=2048, log=log)
    log(f"{stem} {arm} greedy done in {time.time() - t0:.0f}s for {len(recs)} records")


@logged
def gen4_step(arm: str, n_samples: int = 50, chunk_size: int = 256, stem: str = "gen4"):
    """Greedy, then n_samples at T=1 (untruncated), for one arm's records. The seeds depend on
    the paper and the mode only, so a paper gets the same samples in the subset and full runs."""
    from gts.generate import run_prompts
    recs = _gen4_records(arm, stem)
    t0 = time.time()
    run_prompts(llm, recs, f"{OUT}/{stem}_{arm}_greedy", mode=f"gen4_{arm}_greedy", n=1, temperature=0.0,
                chunk_size=2048, log=log)
    run_prompts(llm, recs, f"{OUT}/{stem}_{arm}_samples", mode=f"gen4_{arm}_samples", n=n_samples,
                temperature=1.0, chunk_size=chunk_size, log=log)
    log(f"{stem} {arm} done in {time.time() - t0:.0f}s for {len(recs)} records")


@logged
def gen4_score_step(arm: str, chunk_size: int = 20000, stem: str = "gen4"):
    """Session 3's authors-to-title check for the top-10 candidates of one arm's samples:
    log P(title | "Lastname, F. et al. (year).") and, once per paper, after "Anonymous (year).".
    Candidates come from the full answers (prefix included), as gts.selection builds them."""
    from gts.data import load_papers
    from gts.formats import full_answer
    from gts.generate import read_chunks, run_score
    from gts.selection import build_candidate_score_records
    recs = {r["paper_id"]: r for r in _gen4_records(arm, stem)}
    samples = {r["paper_id"]: [full_answer(recs[r["paper_id"]]["fmt"], t, recs[r["paper_id"]].get("prefix"))
                               for t in r["texts"]]
               for r in read_chunks(f"{OUT}/{stem}_{arm}_samples")}
    papers = load_papers()
    records = [r for r in build_candidate_score_records(papers[papers.paper_id.isin(samples)], samples)
               if r["kind"] == "title"]
    t0 = time.time()
    run_score(llm, records, f"{OUT}/{stem}_{arm}_score", chunk_size=chunk_size, log=log)
    log(f"{stem} score {arm} done in {time.time() - t0:.0f}s for {len(records)} records")


@logged
def session4_main():
    """The control-subset pilot without bib0's samples (bib0's greedy answers are mostly "<NAME>"
    placeholders): about 40 minutes on G4."""
    for arm in ("chat3", "list3"):
        gen4_step(arm)
    for arm in ("chat3", "list3"):
        gen4_score_step(arm)
    for arm in ("list3_cue", "chat0_anchor", "list3_anchor"):
        gen4_step(arm)
    gen4_greedy_only("bib0")
    log("MAIN DONE")


@logged
def session4_bib3(max_placeholder: float = 0.10):
    """bib3's greedy answers on the subset; its 50 samples and the reverse check only when few
    greedy answers are "<NAME>" placeholders. Then the run's metadata and the archive."""
    from gts.formats import full_answer
    from gts.generate import read_chunks
    gen4_greedy_only("bib3")
    rows = sorted(read_chunks(f"{OUT}/gen4_bib3_greedy"), key=lambda r: r["record_id"])
    share = sum("<NAME>" in r["texts"][0] for r in rows) / len(rows)
    log(f"bib3 greedy: {share:.1%} of {len(rows)} answers hold <NAME>")
    for r in rows[:6]:
        log(f"[bib3] {r['texts'][0][:110]!r} => {full_answer('bib3', r['texts'][0])[:110]!r}")
    arms = ["chat3", "list3", "list3_cue", "chat0_anchor", "list3_anchor"]
    if share <= max_placeholder:
        gen4_step("bib3")
        gen4_score_step("bib3")
        arms.append("bib3")
    else:
        log(f"bib3 samples skipped: placeholder share above {max_placeholder:.0%}")
    meta_step({"session": 4,
               "gen4": {"arms_sampled": arms, "greedy_only": ["bib0"] + ([] if "bib3" in arms else ["bib3"]),
                        "scored": ["chat3", "list3"] + (["bib3"] if "bib3" in arms else []),
                        "greedy": {"n": 1, "temperature": 0.0},
                        "samples": {"n": 50, "temperature": 1.0, "top_p": 1.0}, "max_new_tokens": 96,
                        "note": "bib0 greedy answers were mostly <NAME> placeholders, so bib0 was not "
                                "sampled; bib3 (three complete BibTeX entries first) was added"},
               "gpu_memory_utilization": spec["gpu_memory_utilization"]})
    pack("outputs_s4.tar.gz")
    log("ALL DONE")


@logged
def session4_full_greedy(arms=("bib3", "list3", "chat3", "bib0")):
    """Greedy answers of the other formats on every paper (about 10 minutes on G4), to compare
    with the paper's prompt on the full test split, then the metadata and the archive."""
    for arm in arms:
        gen4_greedy_only(arm, "gen4all")
    meta_step({"session": "4-full-greedy",
               "gen4all": {"arms_greedy": list(arms), "greedy": {"n": 1, "temperature": 0.0}, "max_new_tokens": 96},
               "gpu_memory_utilization": spec["gpu_memory_utilization"]})
    pack("outputs_s4all.tar.gz")
    log("ALL DONE")


log("session4 loaded")
