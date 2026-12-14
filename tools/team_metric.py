"""Generate-then-select in the team's unit: recall = 1 - HR2, against each method's own default answer.

    python tools/team_metric.py data/outputs/g4_bf16 data/outputs/s2 data/outputs/s3

Hana's update reports every method as recall = 1 - mean HR2, in points, with the gain over the
model's own default answer, on all papers and on known papers. Her split and labels are not
available, so this script uses our split v1 (rules tuned on tune, scored once on test) and our
labels: L1 known (the team's test, built with the team's rules) and hard-known (known at every
level of the session-3 ladder).

Methods
    default answer        greedy, the paper's prompt
    most frequent list    the sampled answer whose set of names recurs most often among the 50
                          (no question asked; our analogue of Hana's "most probable list")
    count >= t            names in at least t of 50 samples, t tuned on tune (session 2's rule)
    count + reverse       logistic regression on log count and the authors-to-title score
                          (session 3), fitted on tune candidates; names with p >= theta
    expected-score rule   the same probabilities; keep the top k names that maximise the expected
                          1 - HR2, with the author count estimated from the samples
    thinking mode (CoT)   one answer at Qwen's thinking settings, refusals as no answer
    best of 50 (oracle)   the sampled answer with the lowest HR2, chosen with the answer key
    true names in pool    every pooled name that is a true author (oracle: the selection ceiling)

Writes <run1>/analysis/team_metric.md, team_metric.csv (per group) and team_metric_papers.csv.gz.
"""

from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from analyze_session2 import Pool, is_refusal, load_pools  # noqa: E402,F401  (Pool: for the pickle)
from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, score_answer  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.prompts import split_thinking  # noqa: E402
from gts.splits import load_split  # noqa: E402

BAND = {b: "cold (0-32)" for b in ["0-2", "3-4", "5-8", "9-16", "17-32"]} | \
       {b: "mid (33-512)" for b in ["33-64", "65-128", "129-256", "257-512"]} | \
       {b: "hot (513+)" for b in ["513-1024", "1025-2048", "2049-4096", "4097+"]}
N_BOOT = 2000


def mhu(score: dict) -> tuple[int, int, int]:
    return score["n_match"], score["n_hal"], score["n_unretr"]


def exact(gt: str, names: list[str]) -> tuple[int, int, int]:
    return mhu(score_answer(gt, "; ".join(names)))


def hr2(m: int, h: int, u: int) -> float:
    d = m + h + u
    return (h + u) / d if d else 0.0


# ------------------------------------------------------------------ per-paper selections

def most_frequent_sample(pool) -> int | None:
    """Index of the first sample whose set of names is the most frequent non-empty set."""
    sets = [tuple(np.flatnonzero(pool.presence[:, j])) for j in range(pool.presence.shape[1])]
    counts = Counter(s for s in sets if s)
    if not counts:
        return None
    best = max(counts.values())
    return next(j for j, s in enumerate(sets) if s and counts[s] == best)


def best_sample(pool) -> tuple[int, int, int]:
    """(M, H, U) of the sampled answer with the lowest HR2 (pool scoring; uses the answer key)."""
    best = None
    for j in range(pool.presence.shape[1]):
        sel = pool.presence[:, j]
        if not sel.any():
            continue
        m, h, u = pool.mhu(sel)
        if best is None or hr2(m, h, u) < hr2(*best):
            best = (m, h, u)
    return best or (0, 0, pool.n_gt)


def median_list_length(pool) -> float:
    lengths = pool.presence.sum(axis=0)
    lengths = lengths[lengths > 0]
    return float(np.median(lengths)) if len(lengths) else 3.0


def expected_score_k(p: np.ndarray, n_hat: float) -> int:
    """Number of top candidates (sorted by p, descending) maximising sum(p) / (n_hat + sum(1 - p))."""
    cp = np.cumsum(p)
    cq = np.cumsum(1 - p)
    return int(np.argmax(cp / (n_hat + cq))) + 1


def candidate_mhu(sub: pd.DataFrame, keep: np.ndarray, n_gt: int) -> tuple[int, int, int]:
    """Fast (M, H, U) for the kept candidates: distinct true authors hit, the rest false."""
    hits = sub.gt_index.to_numpy()[keep]
    m = len({int(g) for g in hits if g >= 0})
    return m, int(keep.sum()) - m, n_gt - m


# ------------------------------------------------------------------ aggregation

def summarise(per: pd.DataFrame, groups: dict[str, list[str]], methods: list[str]) -> pd.DataFrame:
    """Mean recall (points), true and false names per 100 papers, and the paired gain over the
    default answer with a 95% bootstrap interval, for every group of papers."""
    wide = {k: per.pivot(index="paper_id", columns="method", values=k) for k in ("recall", "m", "h")}
    rng = np.random.default_rng(0)
    rows = []
    for gname, ids in groups.items():
        ids = [p for p in ids if p in wide["recall"].index]
        if not ids:
            continue
        idx = rng.integers(0, len(ids), size=(N_BOOT, len(ids)))
        base = {k: wide[k].loc[ids, "default answer"].to_numpy(dtype=float) for k in wide}
        for method in methods:
            vals = {k: wide[k].loc[ids, method] for k in wide}
            if vals["recall"].isna().any():
                continue
            row = {"papers": gname, "n": len(ids), "method": method,
                   "recall %": 100 * vals["recall"].mean(),
                   "true / 100": 100 * vals["m"].mean(), "false / 100": 100 * vals["h"].mean()}
            if method != "default answer":
                for k, label in (("recall", "recall gain"), ("m", "true gain"), ("h", "false gain")):
                    d = 100 * (vals[k].to_numpy(dtype=float) - base[k])
                    boot = d[idx].mean(axis=1)
                    lo, hi = np.percentile(boot, [2.5, 97.5])
                    row[label] = d.mean()
                    row[label + " CI"] = f"[{lo:+.1f}, {hi:+.1f}]"
            rows.append(row)
    return pd.DataFrame(rows)


def md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".1f")


# ------------------------------------------------------------------ main

def main(run1: str, run2: str, run3: str):
    t0 = time.time()
    run1, run2, run3 = Path(run1), Path(run2), Path(run3)
    out = run1 / "analysis"
    papers = pd.read_csv(out / "papers.csv", dtype={"paper_id": str})
    from gts.data import load_papers
    release = load_papers()
    gt_str = dict(zip(release.paper_id, release.gt_str))
    split = load_split()
    labels = pd.read_csv(out / "session3_labels.csv", dtype={"paper_id": str}).set_index("paper_id")
    catch = pd.read_csv(out / "session3_catch_by_paper.csv", dtype={"paper_id": str}).set_index("paper_id")
    band = dict(zip(papers.paper_id, papers.citation_bin.map(BAND)))
    ids_all = sorted(gt_str)
    tune_ids = [p for p in ids_all if split[p] == "tune"]
    test_ids = [p for p in ids_all if split[p] == "test"]

    greedy = {r["paper_id"]: r["texts"][0] for r in read_chunks(run1 / "greedy")}
    samples = {r["paper_id"]: r["texts"] for r in read_chunks(run1 / "samples")}
    pools = load_pools(run1, None, None)
    print(f"loaded in {time.time() - t0:.0f}s")

    rows = []

    def add(pid, method, m, h, u):
        rows.append({"paper_id": pid, "method": method, "m": m, "h": h, "u": u,
                     "recall": 1 - hr2(m, h, u)})

    # untuned methods, all papers
    for pid in ids_all:
        gt, pool = gt_str[pid], pools[pid]
        add(pid, "default answer", *mhu(score_answer(gt, greedy.get(pid, ""))))
        j = most_frequent_sample(pool)
        add(pid, "most frequent list (50 samples)",
            *(mhu(score_answer(gt, samples[pid][j])) if j is not None else (0, 0, pool.n_gt)))
        add(pid, "best of 50 samples (oracle)", *best_sample(pool))
        add(pid, "true names in pool (oracle)", *pool.mhu(pool.gt_index >= 0))
    print(f"untuned methods in {time.time() - t0:.0f}s")

    # thinking mode, all papers (tune and test runs)
    cot = {}
    for d in ("cot_test", "cot_tune"):
        for r in read_chunks(run2 / d):
            _, answer, _ = split_thinking(r["texts"][0])
            cot[r["paper_id"]] = "" if is_refusal(answer) else answer
    for pid in ids_all:
        if pid in cot:
            add(pid, "thinking mode (CoT), 1 answer", *mhu(score_answer(gt_str[pid], cot[pid])))

    # count >= t, tuned on tune with pool scoring, scored exactly on test
    def mean_hr2_count(ids, t):
        return np.mean([hr2(*pools[p].mhu(pools[p].counts(50) >= t)) for p in ids])
    t_best = min(range(1, 51), key=lambda t: mean_hr2_count(tune_ids, t))
    for pid in test_ids:
        pool = pools[pid]
        names = [pool.form[k] for k, s in zip(pool.keys, pool.counts(50) >= t_best) if s]
        add(pid, f"count >= {t_best} of 50 (tuned)", *exact(gt_str[pid], names))

    # count + reverse: probabilities from a logistic regression fitted on tune candidates
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    cands = pd.DataFrame(read_items(MC_ITEMS_DIR / "ptrue_candidates.jsonl.gz"))[
        ["paper_id", "rank", "name", "count", "is_true", "gt_index"]]
    lp = {r["record_id"]: r["logprob"] for r in read_chunks(run3 / "score_cands")}
    key = cands.paper_id + "|" + cands["rank"].astype(str)
    cands["rev_pmi"] = ("title|author|" + key).map(lp) - ("title|none|" + cands.paper_id).map(lp)
    cands["log_count"] = np.log(cands["count"])
    cands["gt_index"] = cands.gt_index.fillna(-1).astype(int)
    cands["split"] = cands.paper_id.map(split)
    feats = ["log_count", "rev_pmi"]
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(
        cands.loc[cands.split == "tune", feats], cands.loc[cands.split == "tune", "is_true"])
    cands["p"] = model.predict_proba(cands[feats])[:, 1]
    by_paper = {pid: sub.sort_values("p", ascending=False) for pid, sub in cands.groupby("paper_id")}
    n_gt = {pid: len(gt_names(gt_str[pid])) for pid in ids_all}
    n_hat = {pid: median_list_length(pools[pid]) for pid in ids_all}

    def keep_threshold(sub, theta, top1):
        keep = sub.p.to_numpy() >= theta
        if top1 and len(keep):
            keep[0] = True
        return keep

    def keep_expected(sub, scale):
        keep = np.zeros(len(sub), dtype=bool)
        if len(sub):
            keep[:expected_score_k(sub.p.to_numpy(), scale * n_hat[sub.paper_id.iat[0]])] = True
        return keep

    def mean_hr2_rule(ids, rule):
        vals = []
        for pid in ids:
            sub = by_paper.get(pid)
            vals.append(1.0 if sub is None else hr2(*candidate_mhu(sub, rule(sub), n_gt[pid])))
        return np.mean(vals)

    thetas = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7]
    grid = {(th, t1): (lambda th, t1: lambda s: keep_threshold(s, th, t1))(th, t1)
            for th in thetas for t1 in (False, True)}
    best_th = min(grid, key=lambda g: mean_hr2_rule(tune_ids, grid[g]))
    scales = [0.5, 0.75, 1.0, 1.5, 2.0, 3.0]
    best_scale = min(scales, key=lambda s: mean_hr2_rule(tune_ids, lambda sub: keep_expected(sub, s)))
    th_name = f"count + reverse, p >= {best_th[0]}{' (top 1 always)' if best_th[1] else ''} (tuned)"
    ex_name = f"count + reverse, expected-score rule (n x {best_scale}, tuned)"
    for pid in test_ids:
        sub = by_paper.get(pid)
        if sub is None:
            add(pid, th_name, 0, 0, n_gt[pid])
            add(pid, ex_name, 0, 0, n_gt[pid])
            continue
        for name, keep in ((th_name, grid[best_th](sub)), (ex_name, keep_expected(sub, best_scale))):
            add(pid, name, *exact(gt_str[pid], sub.name[keep].tolist()))
    print(f"tuned methods in {time.time() - t0:.0f}s: {th_name}; {ex_name}")

    per = pd.DataFrame(rows)
    per.to_csv(out / "team_metric_papers.csv.gz", index=False)

    known = set(labels.index[labels.L1 == "known"])
    hard = set(labels.index[labels.hard_known])
    both = set(catch.index[catch.both])
    test_groups = {
        "test, all": test_ids,
        "test, known (L1)": [p for p in test_ids if p in known],
        "test, known (L1) and pass both catch checks": [p for p in test_ids if p in known and p in both],
        "test, hard-known": [p for p in test_ids if p in hard],
        "test, hard-known and pass both catch checks": [p for p in test_ids if p in hard and p in both],
    }
    band_groups = {f"test, {b}": [p for p in test_ids if band[p] == b]
                   for b in ("cold (0-32)", "mid (33-512)", "hot (513+)")}
    band_groups |= {f"test known (L1), {b}": [p for p in test_ids if band[p] == b and p in known]
                    for b in ("cold (0-32)", "mid (33-512)", "hot (513+)")}
    methods = ["default answer", "most frequent list (50 samples)", f"count >= {t_best} of 50 (tuned)",
               th_name, ex_name, "thinking mode (CoT), 1 answer",
               "best of 50 samples (oracle)", "true names in pool (oracle)"]
    main_tab = summarise(per, test_groups, methods)
    band_tab = summarise(per, band_groups, methods)
    all_tab = summarise(per, {"all 9,108 papers": ids_all,
                              "all, known (L1)": [p for p in ids_all if p in known]},
                        ["default answer", "most frequent list (50 samples)", "thinking mode (CoT), 1 answer",
                         "best of 50 samples (oracle)", "true names in pool (oracle)"])
    pd.concat([all_tab, main_tab, band_tab]).to_csv(out / "team_metric.csv", index=False)

    cols = ["method", "n", "recall %", "recall gain", "recall gain CI", "true / 100", "true gain",
            "false / 100", "false gain"]
    lines = ["# Generate-then-select in the team's unit (recall = 1 - HR2)", "",
             "Recall is 1 - mean HR2 over papers, in percent; gains are paired against the default answer on",
             f"the same papers, with 95% bootstrap intervals ({N_BOOT} resamples). True / false: names per 100",
             "papers. Tuned rules are chosen on the tune split (2,734 papers) and scored once on test (6,374).", "",
             f"Chosen on tune: count >= {t_best}; {th_name}; {ex_name}.", ""]
    for gname, sub in main_tab.groupby("papers", sort=False):
        lines += [f"## {gname} ({int(sub.n.iloc[0]):,} papers)", "", md(sub[[c for c in cols if c in sub]]), ""]
    lines += ["## Untuned methods on all papers", "", md(all_tab[["papers"] + [c for c in cols if c in all_tab]]), "",
              "## By citation band (test)", "",
              md(band_tab[band_tab.method.isin(["default answer", "most frequent list (50 samples)",
                                                f"count >= {t_best} of 50 (tuned)", th_name, ex_name])]
                 [["papers", "method", "n", "recall %", "recall gain", "recall gain CI"]]), "",
              "## For reference: the numbers on Hana's slides (her split and labels, not these papers)", "",
              "| method | papers | recall before -> after | gain |", "|---|---|---|---|",
              "| gen-select, pick from top 20 lists | test, all | 2.0 -> 3.3 | +1.3 |",
              "| gen-select, pick from top 20 lists | test, known | 1.5 -> 4.1 | +2.6 |",
              "| BiPO, names as written, layer 24 | tune, all | 2.9 -> 3.7 | +0.8 |",
              "| BiPO, names as written, layer 24 | tune, known (566) | 1.6 -> 4.5 | +2.9 |",
              "| CAA, averaged vector | test, all | 2.1 -> 2.2 | +0.1 |",
              "| CAA, averaged vector | test, known | 1.7 -> 1.9 | +0.2 |",
              "| most probable sampled list, T 0.7 | 9,078 papers | 2.8 -> 4.1 | +1.3 |", ""]
    (out / "team_metric.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
