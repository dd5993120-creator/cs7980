"""Session 5, no new generation: how "never generated" depends on the number of samples.

    python tools/analyze_session5_reach_k.py

From session 1's per-author hit counts (data/outputs/g4_bf16/analysis/author_hits.csv.gz: for each
true author, and for the authors of three topic-matched partner papers, how many of the paper's 50
samples name them), the unbiased estimate of P(named by at least one of k samples)
(gts.coverage.coverage_at_k) for k = 1 ... 50. Per 100 papers: true authors that the default
answer misses but k samples reach, the same for the partners' authors (the topic baseline: what
knowing the topic alone reaches), and their difference. By L1 label, hard-known and citation band.
Writes data/outputs/s5/analysis/reach_by_k.md and .csv.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from s5_common import ANALYSIS, BAND, ROOT, context

from gts.coverage import coverage_at_k  # noqa: E402

KS = (1, 2, 5, 10, 20, 50)


def main():
    c = context()
    hits = pd.read_csv(ANALYSIS / "author_hits.csv.gz", dtype={"paper_id": str})
    true_rows = hits[(hits.kind == "true") & ~hits.in_default]
    missed = true_rows.groupby("paper_id").size()
    topic_rows = hits[hits.kind == "chance_topic"]
    per = {}
    for k in KS:
        reach = true_rows.assign(p=[coverage_at_k(int(n), int(h), k) for n, h in zip(true_rows.n_samples, true_rows.hits)])
        rate = topic_rows.assign(p=[coverage_at_k(int(n), int(h), k) for n, h in zip(topic_rows.n_samples, topic_rows.hits)])
        # as in tools/analyze_run.py: the baseline is the missed true authors times the share of the
        # topic partners' authors that k samples reach
        topic = missed * rate.groupby("paper_id")["p"].mean().reindex(missed.index).fillna(0)
        per[k] = pd.DataFrame({"true": reach.groupby("paper_id")["p"].sum(), "topic": topic}).reindex(c["ids"]).fillna(0.0)
    labels = pd.read_csv(ANALYSIS / "session3_labels.csv", dtype={"paper_id": str}).set_index("paper_id")
    groups = {"all": c["ids"]}
    for lab in ("known", "notsure", "unknown", "recalled"):
        groups[f"L1 {lab}"] = [p for p in c["ids"] if labels.L1.get(p) == lab]
    groups["hard-known"] = [p for p in c["ids"] if p in c["hard"]]
    for band in ("cold (0-32)", "mid (33-512)", "hot (513+)"):
        groups[band] = [p for p in c["ids"] if BAND[c["bin"][p]] == band]
    rows = []
    for g, ids in groups.items():
        for k in KS:
            df = per[k].loc[ids]
            rows.append({"papers": g, "n": len(ids), "k": k, "reached / 100": 100 * df["true"].mean(),
                         "topic baseline / 100": 100 * df["topic"].mean(),
                         "net / 100": 100 * (df["true"] - df["topic"]).mean()})
    table = pd.DataFrame(rows)
    out = ROOT / "data" / "outputs" / "s5" / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "reach_by_k.csv", index=False)
    wide = table.pivot(index="papers", columns="k", values="net / 100").reindex(list(groups))
    lines = ["# True authors the default answer misses, reached by k of the 50 samples (per 100 papers)", "",
             "Net of the topic baseline (the authors of the three most similar titles in the field). Unbiased "
             "estimates from the 50 samples (pass@k).", "", wide.to_markdown(floatfmt=".1f"), "",
             "Full table (reached, topic baseline, net):", "", table.to_markdown(index=False, floatfmt=".2f"), ""]
    (out / "reach_by_k.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))


if __name__ == "__main__":
    main()
