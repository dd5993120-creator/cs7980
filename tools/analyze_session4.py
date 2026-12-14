"""Session 4: does the way we ask change what the model can name?

    python tools/analyze_session4.py data/outputs/g4_bf16 data/outputs/s2 data/outputs/s4

Arms (tools/build_session4_items.py; chat0 is the paper's prompt, from sessions 1 and 2):
    chat0, chat3, list3, bib3       four ways to ask, each with a greedy answer and 50 samples
    bib0                            greedy answers only: most were "<NAME>" placeholders
    list3_cue                       the listing, started with the true first author (measurement)
    list3_anchor, chat0_anchor      started with the selector's top candidate (method)
An arm without samples appears in section 1 only.

Sections
    1. Greedy answers per format: recall (1 - HR2), true and false names per 100 papers
    2. Samples per format: coverage@k of the true authors, net of a topic-matched chance baseline
    3. Selection per format: count >= t over 50 samples, t tuned on the subset's tune papers
    4. Pooling formats at a fixed budget: 25 + 25 samples against 50 of one format
    5. The cue: given the true first author, how many co-authors can the model name?
    6. Anchors: started with the selector's top candidate, by whether that candidate is true;
       base + anchored samples against 100 base samples at the same budget
    7. The best selector (count + reverse check) per format, against chat0 treated the same way
       (chat0's reverse scores are session 3's, in <run4>/../s3/score_cands)

Papers: the 1,023-paper control subset (up to 10 per field x citation bin). It over-weights the
rare high-citation bins, so its levels are higher than the full sample's: compare arms, not levels.
Writes <run4>/analysis/session4_summary.md and CSV tables.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze_session2 import Pool  # noqa: E402
from gts.coverage import author_table, coverage_at_k  # noqa: E402
from gts.data import load_papers  # noqa: E402
from gts.formats import full_answer, normalize_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, matched_gt_indices, score_answer  # noqa: E402
from gts.mc import control_subset, read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.splits import load_split  # noqa: E402

FORMATS = ("chat0", "chat3", "list3", "bib0", "bib3")
ARM_FMT = {"chat0": "chat0", "chat3": "chat3", "list3": "list3", "bib0": "bib0", "bib3": "bib3",
           "list3_cue": "list3", "list3_anchor": "list3", "chat0_anchor": "chat0"}
PLACEHOLDER = "<NAME>"
BAND = {b: "cold (0-32)" for b in ["0-2", "3-4", "5-8", "9-16", "17-32"]} | \
       {b: "mid (33-512)" for b in ["33-64", "65-128", "129-256", "257-512"]} | \
       {b: "hot (513+)" for b in ["513-1024", "1025-2048", "2049-4096", "4097+"]}
KS = (1, 5, 10, 20, 50)
N_BOOT = 2000


def md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".3f")


def hr2(m, h, u):
    d = m + h + u
    return (h + u) / d if d else 0.0


def boot_ci(diff: np.ndarray, seed: int = 0) -> str:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(N_BOOT, len(diff)))
    lo, hi = np.percentile(diff[idx].mean(axis=1), [2.5, 97.5])
    return f"[{lo:+.2f}, {hi:+.2f}]"


# ------------------------------------------------------------------ loading

def load_arms(run1: Path, run2: Path, run4: Path, ids: set[str]) -> dict:
    """For every arm: greedy answer and 50 samples per paper, as full answers (prefix included),
    continuations (prefix excluded), tokens, and the record (prefix, prefix_true, prefix_p)."""
    arms = {}
    greedy = {r["paper_id"]: r for r in read_chunks(run1 / "greedy") if r["paper_id"] in ids}
    samples = {r["paper_id"]: r for r in read_chunks(run1 / "samples") if r["paper_id"] in ids}
    arms["chat0"] = {"greedy": {p: r["texts"][0] for p, r in greedy.items()},
                     "samples": {p: r["texts"][:50] for p, r in samples.items()},
                     "cont": {p: r["texts"][:50] for p, r in samples.items()},
                     "tokens": {p: r["n_tokens"][:50] for p, r in samples.items()}, "records": {}}
    s200 = {r["paper_id"]: r for r in read_chunks(run2 / "samples200") if r["paper_id"] in ids}
    arms["chat0_200"] = {"samples": {p: r["texts"] for p, r in s200.items()},
                         "tokens": {p: r["n_tokens"] for p, r in s200.items()}}
    for arm, fmt in ARM_FMT.items():
        if arm == "chat0" or not (run4 / f"gen4_{arm}_greedy").exists():
            continue
        records = {r["paper_id"]: r for r in read_items(MC_ITEMS_DIR / f"gen4_{arm}.jsonl.gz")}
        g = {r["paper_id"]: r["texts"][0] for r in read_chunks(run4 / f"gen4_{arm}_greedy")}
        pref = {p: r.get("prefix") for p, r in records.items()}
        arms[arm] = {
            "greedy": {p: full_answer(fmt, t, pref.get(p)) for p, t in g.items()},
            "greedy_cont": {p: normalize_answer(fmt, t) for p, t in g.items()},
            "records": records,
        }
        if not (run4 / f"gen4_{arm}_samples").exists():
            continue  # greedy only: no "samples" key, so sections 2-6 leave the arm out
        s = {r["paper_id"]: r for r in read_chunks(run4 / f"gen4_{arm}_samples")}
        arms[arm] |= {
            "samples": {p: [full_answer(fmt, t, pref[p]) for t in r["texts"]] for p, r in s.items()},
            "cont": {p: [normalize_answer(fmt, t) for t in r["texts"]] for p, r in s.items()},
            "tokens": {p: r["n_tokens"] for p, r in s.items()},
            "finish": {p: r["finish"] for p, r in s.items()},
        }
    return arms


def sampled(arms) -> list[str]:
    """The formats that have 50 samples per paper."""
    return [a for a in FORMATS if "samples" in arms.get(a, {})]


# ------------------------------------------------------------------ sections

def greedy_section(arms, ids, gt_str, band, lines, out):
    rows, per = [], {}
    for arm in FORMATS:
        if arm not in arms:
            continue
        per[arm] = pd.DataFrame([{"paper_id": p, **dict(zip(("m", "h", "u"), mhu(score_answer(gt_str[p], arms[arm]["greedy"].get(p, "")))))}
                                 for p in ids])
        per[arm]["recall"] = [1 - hr2(m, h, u) for m, h, u in per[arm][["m", "h", "u"]].to_numpy()]
        per[arm]["band"] = per[arm].paper_id.map(band)
    for group in ("all", "cold (0-32)", "mid (33-512)", "hot (513+)"):
        for arm, df in per.items():
            sub = df if group == "all" else df[df.band == group]
            base = per["chat0"].set_index("paper_id").loc[sub.paper_id]
            row = {"papers": group, "n": len(sub), "format": arm, "recall %": 100 * sub.recall.mean(),
                   "true / 100": 100 * sub.m.mean(), "false / 100": 100 * sub.h.mean(),
                   "papers with a true author": (sub.m > 0).mean(),
                   f"answers with {PLACEHOLDER}": np.mean([PLACEHOLDER in arms[arm]["greedy"].get(p, "")
                                                         for p in sub.paper_id])}
            if arm != "chat0":
                d = 100 * (sub.recall.to_numpy() - base.recall.to_numpy())
                row |= {"recall gain": d.mean(), "gain CI": boot_ci(d)}
                dm = 100 * (sub.m.to_numpy() - base.m.to_numpy())
                row |= {"true gain": dm.mean(), "true gain CI": boot_ci(dm, 1)}
            rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_greedy.csv", index=False)
    lines += ["## 1. Greedy answers per format", "",
              "Recall = 1 - mean HR2 (percent). Gains are paired against the paper's prompt (chat0) on the same",
              f"papers, with 95% bootstrap intervals ({N_BOOT} resamples). A {PLACEHOLDER} placeholder counts as a",
              "false name, as the paper's matcher scores it.", "", md(table), ""]
    return per


def mhu(score):
    return score["n_match"], score["n_hal"], score["n_unretr"]


def coverage_section(arms, papers, ids, lines, out):
    rows = []
    sub_papers = papers[papers.paper_id.isin(ids)]
    tables = {}
    for arm in sampled(arms):
        table = author_table(sub_papers, {p: arms[arm]["samples"][p] for p in ids},
                             {p: arms[arm]["greedy"].get(p, "") for p in ids}, topic=True)
        tables[arm] = table
        n = 50
        for k in KS:
            cov = {kind: np.mean([coverage_at_k(n, int(c), k) for c in g.hits])
                   for kind, g in table.groupby("kind")}
            tok = np.mean([sum(arms[arm]["tokens"][p][:k]) for p in ids])
            rows.append({"format": arm, "k": k, "tokens / paper": tok, "true coverage": cov["true"],
                         "topic baseline": cov.get("chance_topic", np.nan),
                         "net": cov["true"] - cov.get("chance_topic", np.nan)})
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_coverage.csv", index=False)
    distinct = pd.DataFrame([{"format": arm,
                              "names per answer": np.mean([len(Pool([t], [1], []).keys) for p in ids
                                                           for t in arms[arm]["samples"][p][:10]]),
                              "distinct names in 50 samples": np.mean([len(pools[p].keys) for p in ids])
                              if (pools := arms[arm].get("pools")) else np.nan,
                              "tokens per sample": np.mean([np.mean(arms[arm]["tokens"][p]) for p in ids]),
                              "unfinished (length) share": np.mean([np.mean([f == "length" for f in arms[arm]["finish"][p]])
                                                                    for p in ids]) if "finish" in arms[arm] else np.nan,
                              f"samples with {PLACEHOLDER}": np.mean([np.mean([PLACEHOLDER in t for t in arms[arm]["samples"][p]])
                                                                     for p in ids])}
                             for arm in sampled(arms)])
    lines += ["## 2. Coverage of the true authors by 50 samples, per format", "",
              "Coverage@k: the probability that at least one of k samples names a given true author (unbiased",
              "estimator over the 50), averaged over true authors. Topic baseline: the same for the authors of the",
              "three most similar titles in the field, against this paper's samples. Net = true - baseline.", "",
              md(table), "", md(distinct), ""]
    return tables


def build_pools(arms, ids, gt_list):
    for arm, data in arms.items():
        if "samples" not in data or arm == "chat0_200":
            continue
        # list3_cue covers only papers with two or more authors
        data["pools"] = {p: Pool(data["samples"][p], data["tokens"][p], gt_list[p]) for p in ids if p in data["samples"]}


def tuned_count_rule(pools, tune_ids, test_ids, k=50):
    def mean_hr2(ids, t):
        return np.mean([hr2(*pools[p].mhu(pools[p].counts(k) >= t)) for p in ids])
    t = min(range(1, k + 1), key=lambda t: mean_hr2(tune_ids, t))
    res = [pools[p].mhu(pools[p].counts(k) >= t) for p in test_ids]
    return t, res


def selection_section(arms, ids, split, lines, out):
    tune_ids = [p for p in ids if split[p] == "tune"]
    test_ids = [p for p in ids if split[p] == "test"]
    rows, per = [], {}
    for arm in sampled(arms):
        t, res = tuned_count_rule(arms[arm]["pools"], tune_ids, test_ids)
        rec = np.array([1 - hr2(*r) for r in res])
        per[arm] = rec
        rows.append({"format": arm, "rule (tuned)": f"count >= {t} of 50", "test papers": len(test_ids),
                     "recall %": 100 * rec.mean(), "true / 100": 100 * np.mean([r[0] for r in res]),
                     "false / 100": 100 * np.mean([r[1] for r in res])})
    for row in rows:
        if row["format"] != "chat0":
            d = 100 * (per[row["format"]] - per["chat0"])
            row |= {"recall gain vs chat0": d.mean(), "CI": boot_ci(d)}
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_selection.csv", index=False)
    lines += ["## 3. Selection per format (50 samples, count rule tuned on the subset's tune papers)", "",
              "Fast pool scoring (a kept name is true if it matches a true author at L1-L4).", "", md(table), ""]


def pooled_section(arms, ids, split, gt_list, lines, out):
    """25 samples of one format + 25 of another, against 50 of either (equal samples)."""
    tune_ids = [p for p in ids if split[p] == "tune"]
    test_ids = [p for p in ids if split[p] == "test"]
    rows = []
    combos = [("chat0",), ("list3",), ("chat0", "list3"), ("chat0", "bib3"), ("list3", "bib3"), ("chat0", "chat3"),
              ("chat0", "list3", "bib3")]
    for combo in combos:
        if not all(a in sampled(arms) for a in combo):
            continue
        per_arm = 50 // len(combo)
        pools = {}
        for p in ids:
            texts, toks = [], []
            for a in combo:
                texts += arms[a]["samples"][p][:per_arm]
                toks += arms[a]["tokens"][p][:per_arm]
            pools[p] = Pool(texts, toks, gt_list[p])
        k = per_arm * len(combo)
        t, res = tuned_count_rule(pools, tune_ids, test_ids, k)
        cov = np.mean([(pools[p].gt_index >= 0).sum() / max(len(gt_list[p]), 1) for p in test_ids])
        rows.append({"samples": " + ".join(f"{per_arm} {a}" for a in combo), "rule": f"count >= {t} of {k}",
                     "true names in pool / true authors": cov,
                     "recall %": 100 * np.mean([1 - hr2(*r) for r in res]),
                     "true / 100": 100 * np.mean([r[0] for r in res]), "false / 100": 100 * np.mean([r[1] for r in res])})
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_pooled.csv", index=False)
    lines += ["## 4. Pooling formats at a fixed budget (subset test papers)", "", md(table), ""]


def cue_section(arms, ids, gt_list, lines, out):
    """Given the true first author, the share of the other true authors named."""
    if "list3_cue" not in arms:
        return
    cue = arms["list3_cue"]
    rows = []
    papers_cue = [p for p in ids if p in cue["samples"]]
    for arm, label in (("chat0", "chat0, no cue"), ("list3", "list3, no cue"), ("list3_cue", "list3, cued with the true first author")):
        if arm not in arms:
            continue
        g_hits, s_cov = [], []
        for p in papers_cue:
            rest = gt_list[p][1:]
            if not rest:
                continue
            text = cue["greedy_cont"][p] if arm == "list3_cue" else arms[arm]["greedy"].get(p, "")
            idx = matched_gt_indices(gt_list[p], text)
            g_hits.append(len([i for i in idx if i >= 1]) / len(rest))
            conts = cue["cont"][p] if arm == "list3_cue" else arms[arm]["cont"][p]
            hit = np.zeros(len(gt_list[p]))
            for t in conts:
                for i in matched_gt_indices(gt_list[p], t):
                    hit[i] += 1
            s_cov.append(np.mean([coverage_at_k(50, int(min(c, 50)), 50) for c in hit[1:]]))
        rows.append({"answers": label, "papers": len(g_hits),
                     "co-authors named by the greedy answer": np.mean(g_hits),
                     "co-authors named by any of 50 samples": np.mean(s_cov)})
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_cue.csv", index=False)
    lines += ["## 5. The cue: given the true first author, how many co-authors does the model name?", "",
              "Papers with two or more authors. Co-authors = every true author but the first. Without a cue the",
              "share counts co-authors named anywhere in the answer.", "", md(table), ""]


def anchor_section(arms, ids, split, gt_list, lines, out):
    test_ids = [p for p in ids if split[p] == "test"]
    tune_ids = [p for p in ids if split[p] == "tune"]
    rows = []
    for arm in ("list3_anchor", "chat0_anchor"):
        if arm not in arms:
            continue
        rec = arms[arm]["records"]
        base_arm = "list3" if arm.startswith("list3") else "chat0"
        for truth in (True, False):
            sel = [p for p in ids if p in rec and rec[p]["prefix_true"] == truth]
            g_other, s_other, s_false = [], [], []
            for p in sel:
                anchor_idx = matched_gt_indices(gt_list[p], rec[p]["prefix"])
                others = [i for i in range(len(gt_list[p])) if i not in anchor_idx]
                if not others:
                    continue
                gi = matched_gt_indices(gt_list[p], arms[arm]["greedy_cont"][p])
                g_other.append(len([i for i in gi if i in others]) / len(others))
                pool = Pool(arms[arm]["cont"][p], arms[arm]["tokens"][p], gt_list[p])
                s_other.append(len({int(i) for i in pool.gt_index if i in others}) / len(others))
                s_false.append(int((pool.gt_index < 0).sum()))
            base_other = []
            for p in sel:
                anchor_idx = matched_gt_indices(gt_list[p], rec[p]["prefix"])
                others = [i for i in range(len(gt_list[p])) if i not in anchor_idx]
                if not others:
                    continue
                pool = arms[base_arm]["pools"][p]
                base_other.append(len({int(i) for i in pool.gt_index if i in others}) / len(others))
            rows.append({"answers started with": f"{arm}: selector's top candidate",
                         "top candidate is": "a true author" if truth else "not an author", "papers": len(g_other),
                         "other authors, greedy": np.mean(g_other) if g_other else np.nan,
                         "other authors, any of 50": np.mean(s_other) if s_other else np.nan,
                         f"same, 50 unanchored {base_arm} samples": np.mean(base_other) if base_other else np.nan,
                         "distinct false names in 50": np.mean(s_false) if s_false else np.nan})
    table = pd.DataFrame(rows)
    # the method: 50 base + 50 anchored samples against 100 base samples
    mrows = []
    for arm in ("chat0_anchor", "list3_anchor"):
        if arm not in arms:
            continue
        rec = arms[arm]["records"]
        for gate in (0.0, 0.2, 0.3, 0.4):
            pools = {}
            for p in ids:
                texts = list(arms["chat0"]["samples"][p])
                toks = list(arms["chat0"]["tokens"][p])
                if rec.get(p, {}).get("prefix_p", -1) >= gate and p in arms[arm]["samples"]:
                    texts += arms[arm]["samples"][p]
                    toks += arms[arm]["tokens"][p]
                else:
                    texts += arms["chat0_200"]["samples"][p][50:100]
                    toks += arms["chat0_200"]["tokens"][p][50:100]
                pools[p] = Pool(texts, toks, gt_list[p])
            t, res = tuned_count_rule(pools, tune_ids, test_ids, 100)
            mrows.append({"method (100 samples)": f"50 chat0 + 50 {arm} where p >= {gate}, else 50 more chat0",
                          "rule": f"count >= {t} of 100", "recall %": 100 * np.mean([1 - hr2(*r) for r in res]),
                          "true / 100": 100 * np.mean([r[0] for r in res]), "false / 100": 100 * np.mean([r[1] for r in res])})
    # the same construction with no anchor anywhere: 50 session-1 samples + 50 more from session 2
    pools = {p: Pool(list(arms["chat0"]["samples"][p]) + arms["chat0_200"]["samples"][p][50:100],
                     list(arms["chat0"]["tokens"][p]) + arms["chat0_200"]["tokens"][p][50:100], gt_list[p])
             for p in ids}
    t, res = tuned_count_rule(pools, tune_ids, test_ids, 100)
    mrows.insert(0, {"method (100 samples)": "100 chat0 samples (50 + 50)", "rule": f"count >= {t} of 100",
                     "recall %": 100 * np.mean([1 - hr2(*r) for r in res]),
                     "true / 100": 100 * np.mean([r[0] for r in res]), "false / 100": 100 * np.mean([r[1] for r in res])})
    methods = pd.DataFrame(mrows)
    table.to_csv(out / "session4_anchor.csv", index=False)
    methods.to_csv(out / "session4_anchor_method.csv", index=False)
    lines += ["## 6. Anchors: answers started with the selector's top candidate", "",
              "Other authors = true authors other than the anchor; shares of them named by the greedy",
              "continuation and by any of the 50 sampled continuations, against 50 unanchored samples.", "",
              md(table), "", "**As a method, at 100 samples per paper (subset test papers):**", "", md(methods), ""]


def reverse_section(arms, papers, ids, split, gt_str, gt_list, run3, run4, lines, out):
    """Session 3's best selector on each format's own samples: a logistic regression on log count
    and the authors-to-title check over the top-10 candidates, fitted on the subset's tune papers
    (per format), keep p >= theta (theta and "always keep the top one" tuned on tune), exact
    scoring on test, paired against chat0 treated the same way."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    from gts.selection import build_candidate_score_records

    score_dirs = {"chat0": run3 / "score_cands", "chat3": run4 / "gen4_chat3_score",
                  "list3": run4 / "gen4_list3_score", "bib3": run4 / "gen4_bib3_score"}
    tune_ids = [p for p in ids if split[p] == "tune"]
    test_ids = [p for p in ids if split[p] == "test"]
    sub_papers = papers[papers.paper_id.isin(ids)]
    feats = ["log_count", "rev_pmi"]
    thetas = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7]
    rows, per, per_rows = [], {}, []
    for arm, d in score_dirs.items():
        if arm not in sampled(arms) or not d.exists():
            continue
        recs = [r for r in build_candidate_score_records(sub_papers, {p: arms[arm]["samples"][p] for p in ids})
                if r["kind"] == "title" and r["rank"] is not None]
        lp = {r["record_id"]: r["logprob"] for r in read_chunks(d)}
        cands = pd.DataFrame(recs)
        cands["rev_pmi"] = cands.record_id.map(lp) - ("title|none|" + cands.paper_id).map(lp)
        missing = cands.rev_pmi.isna().mean()
        if missing > 0.01:
            raise ValueError(f"{arm}: {missing:.1%} of candidates have no reverse score in {d}")
        cands = cands.dropna(subset=["rev_pmi"])
        cands["log_count"] = np.log(cands["count"])
        cands["gt_index"] = [min(h) if (h := matched_gt_indices(gt_list[p], n)) else -1
                             for p, n in zip(cands.paper_id, cands.name_shown)]
        tune = cands[cands.paper_id.isin(set(tune_ids))]
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(tune[feats], tune.is_true)
        cands["p"] = model.predict_proba(cands[feats])[:, 1]
        by_paper = {p: s.sort_values("p", ascending=False) for p, s in cands.groupby("paper_id")}

        def keep(s, th, top1):
            k = s.p.to_numpy() >= th
            if top1 and len(k):
                k[0] = True
            return k

        def fast_hr2(p, th, top1):
            s = by_paper.get(p)
            if s is None:
                return 1.0
            k = keep(s, th, top1)
            m = len({int(g) for g in s.gt_index.to_numpy()[k] if g >= 0})
            return hr2(m, int(k.sum()) - m, len(gt_list[p]) - m)

        th, top1 = min(((th, t1) for th in thetas for t1 in (False, True)),
                       key=lambda g: np.mean([fast_hr2(p, *g) for p in tune_ids]))
        res = []
        for p in test_ids:
            s = by_paper.get(p)
            names = s.name_shown[keep(s, th, top1)].tolist() if s is not None else []
            res.append(mhu(score_answer(gt_str[p], "; ".join(names))))
        per[arm] = np.array([1 - hr2(*r) for r in res])
        own = np.array([1 - hr2(*mhu(score_answer(gt_str[p], arms[arm]["greedy"].get(p, "")))) for p in test_ids])
        per_rows += [{"paper_id": p, "format": arm, "greedy recall": g, "selected recall": s}
                     for p, g, s in zip(test_ids, own, per[arm])]
        d_own = 100 * (per[arm] - own)
        test_c = cands[cands.paper_id.isin(set(test_ids))]
        rows.append({"format": arm, "rule (tuned)": f"p >= {th}" + (", top 1 always" if top1 else ""),
                     "test papers": len(test_ids), "greedy recall %": 100 * own.mean(),
                     "gain over own greedy": d_own.mean(), "own-greedy CI": boot_ci(d_own, 2),
                     "recall %": 100 * per[arm].mean(),
                     "true / 100": 100 * np.mean([r[0] for r in res]),
                     "false / 100": 100 * np.mean([r[1] for r in res]),
                     "AUC, reverse check alone": roc_auc_score(test_c.is_true, test_c.rev_pmi),
                     "AUC, count + reverse": roc_auc_score(test_c.is_true, test_c.p),
                     "true among top-10 candidates": test_c.is_true.mean()})
    if not rows:
        return
    for row in rows:
        if row["format"] != "chat0" and "chat0" in per:
            dd = 100 * (per[row["format"]] - per["chat0"])
            row |= {"recall gain vs chat0": dd.mean(), "CI": boot_ci(dd)}
    table = pd.DataFrame(rows)
    table.to_csv(out / "session4_reverse.csv", index=False)
    pd.DataFrame(per_rows).to_csv(out / "session4_reverse_papers.csv.gz", index=False)
    lines += ["## 7. The best selector (count + reverse check) on each format's samples", "",
              "Top-10 candidates of each format's 50 samples; a logistic regression on log count and the",
              "authors-to-title score, fitted per format on the subset's tune papers; keep names with p >= theta",
              "(tuned on tune); exact scoring on the subset's test papers. AUCs are over test candidates.",
              "Greedy recall: the same format's single greedy answer on the same test papers; the gain over it",
              "is what sampling and selection add within a format.", "",
              md(table), ""]


# ------------------------------------------------------------------ main

def main(run1: str, run2: str, run4: str):
    t0 = time.time()
    run1, run2, run4 = Path(run1), Path(run2), Path(run4)
    out = run4 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    papers = load_papers()
    ids = sorted(set(control_subset(papers, per_stratum=10)))
    gt_str = dict(zip(papers.paper_id, papers.gt_str))
    gt_list = {p: gt_names(gt_str[p]) for p in ids}
    band = dict(zip(papers.paper_id, papers.citation_bin.map(BAND)))
    split = load_split()
    arms = load_arms(run1, run2, run4, set(ids))
    ids = [p for p in ids if all(p in arms[a]["samples"] for a in sampled(arms))]
    print(f"loaded {sorted(arms)} for {len(ids)} papers in {time.time() - t0:.0f}s")
    lines = ["# Session 4: how the question is asked", "",
             f"{len(ids)} papers of the control subset ({sum(split[p] == 'tune' for p in ids)} tune, "
             f"{sum(split[p] == 'test' for p in ids)} test). Arms: {', '.join(a for a in arms if a != 'chat0_200')}.", ""]
    greedy_section(arms, ids, gt_str, band, lines, out)
    build_pools(arms, ids, gt_list)
    print(f"pools built in {time.time() - t0:.0f}s")
    coverage_section(arms, papers, ids, lines, out)
    selection_section(arms, ids, split, lines, out)
    pooled_section(arms, ids, split, gt_list, lines, out)
    cue_section(arms, ids, gt_list, lines, out)
    anchor_section(arms, ids, split, gt_list, lines, out)
    reverse_section(arms, papers, ids, split, gt_str, gt_list, run4.parent / "s3", run4, lines, out)
    (out / "session4_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
