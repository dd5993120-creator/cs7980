"""Session 5, part D: does exposure in pretraining text predict recall better than citations?

    python tools/analyze_exposure.py [index]      (default v4_olmo-mix-1124_llama)

Exposure is the number of times a paper's exact title occurs in a large open pretraining corpus
(tools/fetch_exposure.py; as written plus sentence case). It is a proxy for every model: no public
index covers the data of the models studied. For each model with outputs on all papers
(Qwen3-32B, and the newer models of colab/session5_new.py when present), by exposure bin and
against citations:
    named   the greedy answer names at least one true author (chat prompt, bib3)
    recall  1 - HR2 of the greedy answer (the team's unit)
    known   the true list is chosen in at least 3 of 4 orders in the L1 multiple choice
How well each predictor separates papers (AUC of log(1 + count)), and whether exposure adds to
citations in a logistic regression (5-fold cross-validated AUC).
Writes data/outputs/s5/analysis/exposure.md.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from s5_common import ROOT, RUN1, S4ALL, context, greedy_answers, scored_frame

from gts.generate import read_chunks  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402

RUN5 = ROOT / "data" / "outputs" / "s5"
EXPO_BINS = [(0, 0, "0"), (1, 1, "1"), (2, 3, "2-3"), (4, 9, "4-9"), (10, 31, "10-31"), (32, 99, "32-99"),
             (100, 10**12, "100+")]


def expo_bin(n: int) -> str:
    return next(label for lo, hi, label in EXPO_BINS if lo <= n <= hi)


def mc_known(path: Path, items: dict) -> pd.Series:
    won = defaultdict(int)
    for r in read_chunks(path):
        it = items.get(r["item_id"])
        if it is None or it["condition"] != "standard" or not r["letter_logprobs"]:
            continue
        won[it["paper_id"]] += max(r["letter_logprobs"], key=r["letter_logprobs"].get) == it["correct_label"]
    return pd.Series(won, dtype=float) >= 3


def auc(score: np.ndarray, y: np.ndarray) -> float:
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, score)) if 0 < y.sum() < len(y) else float("nan")


def cv_auc(X: np.ndarray, y: np.ndarray) -> float:
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_predict
    p = cross_val_predict(LogisticRegression(max_iter=1000), X, y, cv=5, method="predict_proba")[:, 1]
    return auc(p, y)


def main(index: str = "v4_olmo-mix-1124_llama"):
    c = context()
    rows = [json.loads(line) for line in (ROOT / "data" / "external" / f"exposure_{index}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    ex = pd.DataFrame(rows).drop_duplicates("paper_id").set_index("paper_id")
    ex["mentions"] = ex.title_count.fillna(0) + ex.title_sc_count.fillna(0)
    papers = c["papers"]
    ids = [p for p in c["ids"] if p in ex.index]
    df = pd.DataFrame({"mentions": ex.loc[ids, "mentions"], "citations": papers.loc[ids, "citations"],
                       "author_count": ex.loc[ids, "first_author_count"]})
    df["expo_bin"] = df.mentions.astype(int).map(expo_bin)
    items = {it["item_id"]: it for it in read_items(MC_ITEMS_DIR / "real_team.jsonl.gz")}
    models = {"Qwen3-32B": {"chat": greedy_answers(RUN1 / "greedy", "chat0"),
                            "bib3": greedy_answers(S4ALL / "gen4all_bib3_greedy", "bib3"),
                            "mc": RUN1 / "mc_real_team"}}
    for tag, name in (("gemma4", "Gemma 4 31B"), ("gemma4_fp8", "Gemma 4 31B (FP8)"), ("gemma4_int4", "Gemma 4 31B (QAT int4)"),
                      ("qwen38", "Qwen3.8-27B"), ("qwen38_fp8", "Qwen3.8-27B (FP8)"), ("qwen38_int4", "Qwen3.8-27B (int4)")):
        if (RUN5 / f"s5n_{tag}_bib3_greedy").exists():
            models[name] = {"chat": greedy_answers(RUN5 / f"s5n_{tag}_chat0_greedy", "chat0"),
                            "bib3": greedy_answers(RUN5 / f"s5n_{tag}_bib3_greedy", "bib3"),
                            "mc": RUN5 / f"s5n_{tag}_mc_real_team" if (RUN5 / f"s5n_{tag}_mc_real_team").exists()
                            else RUN5 / f"s5n_{tag}_mc_subset"}
    lines = ["# Exposure in pretraining text against citations", "",
             f"Index {index}; {len(ids):,} of {len(c['ids']):,} papers counted. Mentions = exact title occurrences "
             f"(as written + sentence case), a lower bound.", "",
             f"Spearman correlation of mentions and citations: {df.mentions.corr(df.citations, method='spearman'):.3f}; "
             f"papers with no mention: {(df.mentions == 0).mean():.1%}; median mentions {df.mentions.median():.0f}.", ""]
    for name, m in models.items():
        chat, bib = scored_frame(m["chat"]), scored_frame(m["bib3"])
        d = df.copy()
        d["named_chat"] = (chat.reindex(ids)["m"] > 0).astype(float)
        d["named_bib3"] = (bib.reindex(ids)["m"] > 0).astype(float)
        d["recall_chat"] = chat.reindex(ids)["recall"]
        d["recall_bib3"] = bib.reindex(ids)["recall"]
        known = mc_known(m["mc"], items) if Path(m["mc"]).exists() else pd.Series(dtype=bool)
        d["known"] = known.reindex(ids).astype(float)
        by = d.groupby("expo_bin").agg(n=("mentions", "size"), median_citations=("citations", "median"),
                                       named_chat=("named_chat", "mean"), named_bib3=("named_bib3", "mean"),
                                       recall_chat=("recall_chat", "mean"), recall_bib3=("recall_bib3", "mean"),
                                       known=("known", "mean"))
        by = by.reindex([b for _, _, b in EXPO_BINS])
        for col in ("recall_chat", "recall_bib3"):
            by[col] *= 100
        lines += [f"## {name}", "", "By title mentions (recall in %, others as shares):", "",
                  by.to_markdown(floatfmt=".3f"), ""]
        lc, lm = np.log1p(d.citations.to_numpy()), np.log1p(d.mentions.to_numpy())
        for target in ("named_bib3", "named_chat", "known"):
            ok = d[target].notna().to_numpy()
            y = d[target].to_numpy()[ok].astype(int)
            if not ok.any() or y.sum() == 0:
                continue
            X_c, X_m = lc[ok, None], lm[ok, None]
            lines.append(f"- {target}: AUC of citations {auc(lc[ok], y):.3f}, of mentions {auc(lm[ok], y):.3f}; "
                         f"cross-validated logistic AUC, citations {cv_auc(X_c, y):.3f}, mentions {cv_auc(X_m, y):.3f}, "
                         f"both {cv_auc(np.hstack([X_c, X_m]), y):.3f}")
        # within citation bands: does exposure still separate?
        for band, lo, hi in (("cold (0-32)", 0, 32), ("mid (33-512)", 33, 512), ("hot (513+)", 513, 10**9)):
            sub = d[(d.citations >= lo) & (d.citations <= hi)]
            y = sub.named_bib3.to_numpy().astype(int)
            lines.append(f"  - {band}: {len(sub):,} papers; AUC of mentions for named_bib3 {auc(np.log1p(sub.mentions.to_numpy()), y):.3f}, "
                         f"of citations {auc(np.log1p(sub.citations.to_numpy()), y):.3f}")
        lines.append("")
    out = RUN5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "exposure.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
