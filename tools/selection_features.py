"""Free selection features: what else the 50 samples say about each candidate.

    python tools/selection_features.py data/outputs/g4_bf16 data/outputs/s3

Session 3 found one score that adds to the sample count: the authors-to-title check. This script
asks whether the samples themselves hold more, at no extra generation cost. For each paper's
top-10 candidates (by count), from the 50 sampled lists:

    first_share     share of the lists naming the candidate that name it first
    mean_pos        mean relative position in those lists (0 = first, 1 = last)
    form_share      share of its mentions in its most common written form (a true author may be
                    written the same way; a guessed surname tends to get varying first names)
    co_top          mean pointwise mutual information with the other top-5 candidates: do the
                    lists that name it also name the paper's other frequent names?
    len_match       how close the lengths of the lists naming it are to the paper's median length
    in_greedy       named by the default answer

Logistic regressions are fitted on tune candidates and scored once on test: within-paper AUC,
top-1, and end-to-end recall (1 - HR2) with a keep threshold tuned on tune.
Writes <run1>/analysis/selection_features.md and .csv.
"""

from __future__ import annotations

import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze_session3 import paired_boot, pooled_auc, top1  # noqa: E402
from gts.data import load_papers  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, name_key, score_answer, split_answer  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.splits import load_split  # noqa: E402


def paper_features(texts: list[str], greedy: str, keys: list[tuple]) -> list[dict]:
    lists = []
    forms = defaultdict(Counter)
    for text in texts:
        seen, row = set(), []
        for raw in split_answer(text):
            k = name_key(raw)
            if not k[0] or k in seen:
                continue
            seen.add(k)
            row.append(k)
            forms[k][" ".join(raw.split())] += 1
        lists.append(row)
    n = len(lists)
    present = {k: np.array([k in set(r) for r in lists]) for k in keys}
    lengths = np.array([len(r) for r in lists])
    med = np.median(lengths[lengths > 0]) if (lengths > 0).any() else 0.0
    greedy_keys = {name_key(raw) for raw in split_answer(greedy)}
    top5 = keys[:5]
    out = []
    for k in keys:
        pres = present[k]
        c = int(pres.sum())
        pos = [r.index(k) / max(len(r) - 1, 1) for r in lists if k in r]
        first = sum(1 for r in lists if r and r[0] == k)
        pmis = []
        for o in top5:
            if o == k:
                continue
            both = (pres & present[o]).sum()
            po = present[o].mean()
            pmis.append(np.log((both / n + 1e-3) / (pres.mean() * po + 1e-3)))
        out.append({"first_share": first / c if c else 0.0, "mean_pos": float(np.mean(pos)) if pos else 1.0,
                    "form_share": forms[k].most_common(1)[0][1] / sum(forms[k].values()) if forms[k] else 0.0,
                    "co_top": float(np.mean(pmis)) if pmis else 0.0,
                    "len_match": -float(np.mean(np.abs(lengths[pres] - med))) if c else -10.0,
                    "in_greedy": float(k in greedy_keys)})
    return out


def main(run1: str, run3: str):
    t0 = time.time()
    run1, run3 = Path(run1), Path(run3)
    out = run1 / "analysis"
    split = load_split()
    papers = load_papers()
    gt_str = dict(zip(papers.paper_id, papers.gt_str))
    cands = pd.DataFrame(read_items(MC_ITEMS_DIR / "ptrue_candidates.jsonl.gz"))[
        ["paper_id", "rank", "name", "count", "is_true", "gt_index"]]
    lp = {r["record_id"]: r["logprob"] for r in read_chunks(run3 / "score_cands")}
    key = cands.paper_id + "|" + cands["rank"].astype(str)
    cands["rev_pmi"] = ("title|author|" + key).map(lp) - ("title|none|" + cands.paper_id).map(lp)
    cands["log_count"] = np.log(cands["count"])
    cands["gt_index"] = cands.gt_index.fillna(-1).astype(int)

    samples = {r["paper_id"]: r["texts"] for r in read_chunks(run1 / "samples")}
    greedy = {r["paper_id"]: r["texts"][0] for r in read_chunks(run1 / "greedy")}
    feats = []
    for pid, sub in cands.sort_values(["paper_id", "rank"]).groupby("paper_id", sort=True):
        keys = [name_key(n) for n in sub.name]
        # the candidate's key comes from its "F. Lastname" form, which keeps surname and initial
        for row, f in zip(sub.itertuples(), paper_features(samples[pid], greedy.get(pid, ""), keys)):
            feats.append({"paper_id": pid, "rank": row.rank, **f})
    cands = cands.merge(pd.DataFrame(feats), on=["paper_id", "rank"])
    cands["split"] = cands.paper_id.map(split)
    cands.to_csv(out / "selection_features.csv.gz", index=False)
    print(f"features for {len(cands):,} candidates in {time.time() - t0:.0f}s")

    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    tune, test = cands[cands.split == "tune"], cands[cands.split == "test"].copy()
    free = ["first_share", "mean_pos", "form_share", "co_top", "len_match", "in_greedy"]
    combos = {"count": ["log_count"], "count + reverse": ["log_count", "rev_pmi"],
              "count + free features": ["log_count", *free],
              "count + reverse + free features": ["log_count", "rev_pmi", *free]}
    combos |= {f"count + reverse + {f}": ["log_count", "rev_pmi", f] for f in free}
    rows, models = [], {}
    for col in free:
        rows.append({"score": col + " alone", "AUC": pooled_auc(test, col), "top-1 true": top1(test, col)})
    for name, cols in combos.items():
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)).fit(tune[cols], tune.is_true)
        models[name] = model
        test[name] = model.decision_function(test[cols])
        cands[name + " p"] = model.predict_proba(cands[cols])[:, 1]
        coef = dict(zip(cols, np.round(model[-1].coef_[0], 2)))
        rows.append({"score": "logistic: " + name, "AUC": pooled_auc(test, name), "top-1 true": top1(test, name),
                     "coefficients (standardised)": str(coef)})
    table = pd.DataFrame(rows)
    boot = pd.DataFrame([paired_boot(test, name, "count + reverse") | {"combination": name}
                         for name in ("count + reverse + free features", "count + free features")])

    # end to end: keep candidates with p >= theta (and always the top one), theta tuned on tune
    n_gt = {p: len(gt_names(gt_str[p])) for p in cands.paper_id.unique()}

    def recall_rule(ids_df, pcol, theta):
        vals = []
        for pid, sub in ids_df.groupby("paper_id"):
            sub = sub.sort_values(pcol, ascending=False)
            keep = sub[pcol].to_numpy() >= theta
            keep[0] = True
            hits = sub.gt_index.to_numpy()[keep]
            m = len({int(g) for g in hits if g >= 0})
            h = int(keep.sum()) - m
            u = n_gt[pid] - m
            vals.append(1 - (h + u) / (m + h + u))
        return float(np.mean(vals))

    e2e = []
    for name in ("count + reverse", "count + reverse + free features"):
        pcol = name + " p"
        thetas = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5]
        best = max(thetas, key=lambda th: recall_rule(cands[cands.split == "tune"], pcol, th))
        # exact re-scoring with the paper's matcher on test
        vals, mm, hh = [], 0, 0
        test_ids = sorted(p for p, s in split.items() if s == "test")
        by = {p: s for p, s in cands[cands.split == "test"].groupby("paper_id")}
        for pid in test_ids:
            sub = by.get(pid)
            if sub is None:
                vals.append(0.0)
                continue
            sub = sub.sort_values(pcol, ascending=False)
            keep = sub[pcol].to_numpy() >= best
            keep[0] = True
            s = score_answer(gt_str[pid], "; ".join(sub.name[keep]))
            vals.append(1 - s["hr2"])
            mm, hh = mm + s["n_match"], hh + s["n_hal"]
        e2e.append({"selector": name, "theta (tuned)": best, "test papers": len(test_ids),
                    "recall %": 100 * np.mean(vals), "true / 100": 100 * mm / len(test_ids),
                    "false / 100": 100 * hh / len(test_ids)})
    e2e = pd.DataFrame(e2e)
    table.to_csv(out / "selection_features.csv", index=False)
    lines = ["# Free selection features from the samples", "",
             "Top-10 candidates per paper (by sample count). Logistic regressions fitted on tune candidates,",
             "scored on test candidates. AUC is pooled within papers; top-1 is the share of papers with a true",
             "candidate whose top-scored candidate is true.", "",
             table.to_markdown(index=False, floatfmt=".3f"), "",
             "**Paired bootstrap on test papers, against count + reverse:**", "",
             boot.to_markdown(index=False, floatfmt=".3f"), "",
             "**End to end** (keep candidates with p >= theta and always the top one; theta tuned on tune;",
             "test scored with the paper's matcher):", "", e2e.to_markdown(index=False, floatfmt=".2f"), ""]
    (out / "selection_features.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
