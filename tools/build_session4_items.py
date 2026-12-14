"""Session 4 items: the open question in other formats, anchored and cued.

    python tools/build_session4_items.py data/outputs/g4_bf16 data/outputs/s3 [subset|all] [arm ...]

Writes data/mc_items/gen4_<arm>.jsonl.gz (gen4all_<arm>.jsonl.gz for "all"), one record per paper
(gts.formats builds the prompt):
    chat3          the paper's question after three worked examples
    list3          a three-record paper listing, completed after "Authors:"
    bib0           a BibTeX entry, completed inside "author = {"
    bib3           the same entry after three complete ones (bib0's answers were "<NAME>" placeholders)
    chat0_anchor   the paper's question, its answer started with the selector's top candidate
    list3_anchor   the listing, "Authors:" followed by the selector's top candidate
    list3_cue      the listing, "Authors:" followed by the true first author, on papers with two or
                   more authors. A measurement, not a method: can the model name the co-authors once
                   it is given one true author?

The selector is session 3's logistic regression on log count and the authors-to-title score,
fitted on tune candidates and applied to each paper's 50 ordinary samples (the paper's prompt).
"subset" (default) is the 1,023-paper control subset; "all" is every paper. The three few-shot
example papers are left out either way.
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gts.data import load_papers  # noqa: E402
from gts.formats import FEWSHOT  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, matched_gt_indices  # noqa: E402
from gts.mc import control_subset, read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.selection import candidate_pool  # noqa: E402
from gts.splits import load_split  # noqa: E402

ARMS = {"chat3": ("chat3", None), "list3": ("list3", None), "bib0": ("bib0", None), "bib3": ("bib3", None),
        "chat0_anchor": ("chat0", "top"), "list3_anchor": ("list3", "top"), "list3_cue": ("list3", "first")}


def selector_probabilities(run3: Path) -> pd.DataFrame:
    """P(true author) for every top-10 candidate: count + authors-to-title, fitted on tune."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    cands = pd.DataFrame(read_items(MC_ITEMS_DIR / "ptrue_candidates.jsonl.gz"))[
        ["paper_id", "rank", "name", "count", "is_true"]]
    lp = {r["record_id"]: r["logprob"] for r in read_chunks(run3 / "score_cands")}
    key = cands.paper_id + "|" + cands["rank"].astype(str)
    cands["rev_pmi"] = ("title|author|" + key).map(lp) - ("title|none|" + cands.paper_id).map(lp)
    cands["log_count"] = np.log(cands["count"])
    split = load_split()
    tune = cands[cands.paper_id.map(split) == "tune"]
    feats = ["log_count", "rev_pmi"]
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(tune[feats], tune.is_true)
    cands["p"] = model.predict_proba(cands[feats])[:, 1]
    return cands


def write(name: str, records: list[dict], stem: str = "gen4") -> Path:
    path = MC_ITEMS_DIR / f"{stem}_{name}.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return path


def main(run1: str, run3: str, which: str = "subset", *arms: str):
    run1, run3 = Path(run1), Path(run3)
    papers = load_papers()
    ids = set(control_subset(papers, per_stratum=10)) if which == "subset" else set(papers.paper_id)
    ids -= {e["paper_id"] for e in FEWSHOT}
    rows = papers[papers.paper_id.isin(ids)].sort_values("paper_id").to_dict("records")
    arms = arms or tuple(ARMS)

    top = {}
    if any(ARMS[a][1] == "top" for a in arms):
        samples = {r["paper_id"]: r["texts"] for r in read_chunks(run1 / "samples") if r["paper_id"] in ids}
        cands = selector_probabilities(run3)
        best = cands[cands.paper_id.isin(ids)].sort_values(["paper_id", "p", "rank"], ascending=[True, False, True])
        best = best.drop_duplicates("paper_id").set_index("paper_id")
        for pid in best.index:
            raw = {c["rank"]: c["raw"] for c in candidate_pool(samples[pid])}
            top[pid] = (raw[int(best.at[pid, "rank"])], float(best.at[pid, "p"]))

    for arm in arms:
        fmt, prefix_kind = ARMS[arm]
        records = []
        for p in rows:
            gts = gt_names(p["gt_str"])
            rec = {"record_id": f"{arm}|{p['paper_id']}", "paper_id": p["paper_id"], "arm": arm, "fmt": fmt,
                   "title": p["title"], "year": int(p["year"])}
            if prefix_kind == "top":
                if p["paper_id"] not in top:
                    continue
                name, prob = top[p["paper_id"]]
                rec |= {"prefix": name, "prefix_p": round(prob, 4),
                        "prefix_true": bool(matched_gt_indices(gts, name))}
            elif prefix_kind == "first":
                if len(gts) < 2:
                    continue
                rec |= {"prefix": gts[0], "prefix_true": True}
            records.append(rec)
        path = write(arm, records, "gen4" if which == "subset" else "gen4all")
        extra = ""
        if prefix_kind:
            extra = f"; prefix is a true author for {np.mean([r['prefix_true'] for r in records]):.1%}"
        print(f"{path.name}: {len(records)} records{extra}")


if __name__ == "__main__":
    main(*sys.argv[1:])
