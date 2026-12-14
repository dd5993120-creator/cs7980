"""Session 4 on every paper: the greedy answer in other formats, in the team's unit.

    python tools/analyze_session4_full.py data/outputs/g4_bf16 data/outputs/s4all

Adds each format's greedy answer (colab/session4.py, session4_full_greedy) to the per-paper table
of tools/team_metric.py and reports recall = 1 - mean HR2 with the paired gain over the paper's
prompt (the default answer), on the same groups of papers: test, test known (L1), hard-known,
citation bands, and all papers. The three few-shot example papers (tune split) are left out of
the all-papers group; the test groups never contain them. Nothing is tuned: a format is one
greedy answer, compared with the sampling methods of team_metric.py at their tuned settings.
Writes <run4all>/analysis/session4_full.md and session4_full.csv.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from team_metric import BAND, N_BOOT, hr2, md, summarise  # noqa: E402
from gts.data import load_papers  # noqa: E402
from gts.formats import FEWSHOT, full_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import score_answer  # noqa: E402
from gts.splits import load_split  # noqa: E402

FORMATS = {"bib3": "BibTeX, 3 examples (bib3)", "list3": "listing, 3 examples (list3)",
           "chat3": "chat, 3 examples (chat3)", "bib0": "BibTeX, no example (bib0)"}
PLACEHOLDER = "<NAME>"


def main(run1: str, run4: str):
    t0 = time.time()
    run1, run4 = Path(run1), Path(run4)
    out = run4 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    per = pd.read_csv(run1 / "analysis" / "team_metric_papers.csv.gz", dtype={"paper_id": str})
    release = load_papers()
    gt_str = dict(zip(release.paper_id, release.gt_str))
    papers = pd.read_csv(run1 / "analysis" / "papers.csv", dtype={"paper_id": str})
    band = dict(zip(papers.paper_id, papers.citation_bin.map(BAND)))
    labels = pd.read_csv(run1 / "analysis" / "session3_labels.csv", dtype={"paper_id": str}).set_index("paper_id")
    split = load_split()

    rows, formats, share = [], [], {}
    for arm, label in FORMATS.items():
        d = run4 / f"gen4all_{arm}_greedy"
        if not d.exists():
            continue
        greedy = {r["paper_id"]: r["texts"][0] for r in read_chunks(d)}
        method = f"default answer, {label}"
        formats.append(method)
        share[method] = np.mean([PLACEHOLDER in t for t in greedy.values()])
        for pid, text in greedy.items():
            s = score_answer(gt_str[pid], full_answer(arm, text))
            m, h, u = s["n_match"], s["n_hal"], s["n_unretr"]
            rows.append({"paper_id": pid, "method": method, "m": m, "h": h, "u": u, "recall": 1 - hr2(m, h, u)})
    per = pd.concat([per, pd.DataFrame(rows)], ignore_index=True)
    print(f"scored {len(formats)} formats in {time.time() - t0:.0f}s")

    few = {e["paper_id"] for e in FEWSHOT}
    ids_all = sorted(set(gt_str) - few)
    test_ids = [p for p in ids_all if split[p] == "test"]
    known = set(labels.index[labels.L1 == "known"])
    hard = set(labels.index[labels.hard_known])
    groups = {"test, all": test_ids,
              "test, known (L1)": [p for p in test_ids if p in known],
              "test, hard-known": [p for p in test_ids if p in hard]}
    groups |= {f"test, {b}": [p for p in test_ids if band[p] == b] for b in ("cold (0-32)", "mid (33-512)", "hot (513+)")}
    groups |= {f"all {len(ids_all):,} papers": ids_all, "all, known (L1)": [p for p in ids_all if p in known]}
    sampling = ["count >= 7 of 50 (tuned)", "count + reverse, p >= 0.1 (top 1 always) (tuned)",
                "count + reverse, expected-score rule (n x 0.75, tuned)", "thinking mode (CoT), 1 answer"]
    methods = ["default answer"] + formats + sampling
    table = summarise(per, groups, methods)
    table["answers with <NAME>"] = table.method.map(share)
    table.to_csv(out / "session4_full.csv", index=False)

    cols = ["method", "n", "recall %", "recall gain", "recall gain CI", "true / 100", "true gain", "true gain CI",
            "false / 100", "false gain"]
    lines = ["# Session 4 on every paper: one greedy answer in other formats (recall = 1 - HR2)", "",
             "Each format's greedy answer, against the paper's prompt (the default answer) on the same papers;",
             f"95% bootstrap intervals ({N_BOOT} resamples). The sampling methods (50 samples, rules tuned on the",
             "tune split) are tools/team_metric.py's, for comparison; they are defined on test papers only.", "",
             "Share of greedy answers holding a <NAME> placeholder: "
             + "; ".join(f"{m.removeprefix('default answer, ')} {v:.1%}" for m, v in share.items()) + ".", ""]
    for gname, sub in table.groupby("papers", sort=False):
        lines += [f"## {gname} ({int(sub.n.iloc[0]):,} papers)", "", md(sub[[c for c in cols if c in sub]]), ""]
    (out / "session4_full.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
