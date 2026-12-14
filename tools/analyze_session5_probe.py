"""Session 5, part C: does Qwen3-32B's hidden state mark which of its sampled names are true?

    python tools/analyze_session5_probe.py [run5_dir]     (default data/outputs/s5)

The candidates are each test paper's ten most frequent names across its 50 ordinary samples (the
same as the paper's selection table). The probe is an L2 logistic regression on the residual
stream at the candidate's last token, read as the first name of the answer to the paper's prompt
(colab/session5_probe.py; tune scores out of fold, five folds by paper). Compared on the test
split: within-paper AUC and top-1 for the count, the authors-to-title check, the probe, and their
logistic combinations (fitted on tune); the probe again with another paper's title (the swap
control: if it still separates true from false names, it reads name priors); and the team's unit:
the threshold rule of tools/team_metric.py (keep p >= theta, top 1 always, theta tuned on tune)
with and without the probe.
Writes <run5>/analysis/session5_probe.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from s5_common import ROOT, RUN1, context, fmt_gain, groups, hr2, paired

from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, score_answer  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402

RUN3 = ROOT / "data" / "outputs" / "s3"


def pooled_auc(df: pd.DataFrame, col: str, y: str = "is_true") -> float:
    """Share of within-paper (true, false) pairs in which the true candidate scores higher (ties half)."""
    good = total = 0.0
    for _, g in df.groupby("paper_id"):
        pos, neg = g.loc[g[y].astype(bool), col].to_numpy(), g.loc[~g[y].astype(bool), col].to_numpy()
        if len(pos) and len(neg):
            d = pos[:, None] - neg[None, :]
            good += (d > 0).sum() + 0.5 * (d == 0).sum()
            total += d.size
    return good / total if total else float("nan")


def top1(df: pd.DataFrame, col: str, y: str = "is_true") -> float:
    """Among papers with a true candidate, the share whose top-scored candidate is true."""
    hits = []
    for _, g in df.groupby("paper_id"):
        if g[y].any():
            hits.append(bool(g.loc[g[col].idxmax(), y]))
    return float(np.mean(hits)) if hits else float("nan")


def load_candidates(run5: Path) -> tuple[pd.DataFrame, list[str]]:
    c = context()
    cands = pd.DataFrame(read_items(MC_ITEMS_DIR / "ptrue_candidates.jsonl.gz"))[
        ["paper_id", "rank", "name", "count", "is_true", "gt_index"]]
    lp = {r["record_id"]: r["logprob"] for r in read_chunks(RUN3 / "score_cands")}
    key = cands.paper_id + "|" + cands["rank"].astype(str)
    cands["rev_pmi"] = ("title|author|" + key).map(lp) - ("title|none|" + cands.paper_id).map(lp)
    cands["log_count"] = np.log(cands["count"])
    cands["gt_index"] = cands.gt_index.fillna(-1).astype(int)
    cands["split"] = cands.paper_id.map(c["split"])
    probe = read_chunks(run5 / "s5_probe_scores")
    layers = sorted(probe[0]["scores"], key=lambda s: int(s[1:]))
    own = {(r["paper_id"], r["rank"]): r["scores"] for r in probe if r["condition"] == "own"}
    swap = {(r["paper_id"], r["rank"]): r["scores"] for r in probe if r["condition"] == "swap"}
    for L in layers:
        cands[f"probe_{L}"] = [own.get((p, k), {}).get(L, np.nan) for p, k in zip(cands.paper_id, cands["rank"])]
        cands[f"swap_{L}"] = [swap.get((p, k), {}).get(L, np.nan) for p, k in zip(cands.paper_id, cands["rank"])]
    return cands, layers


def main(run5: str = "data/outputs/s5"):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    c = context()
    cands, layers = load_candidates(run5)
    tune, test = cands[cands.split == "tune"], cands[cands.split == "test"]
    lines = ["# Session 5, part C: a linear probe on the hidden state, for selection", ""]
    rows = []
    for L in layers:
        rows.append({"layer": L, "tune AUC (out of fold)": pooled_auc(tune, f"probe_{L}"),
                     "test AUC": pooled_auc(test, f"probe_{L}"), "test top-1": top1(test, f"probe_{L}"),
                     "swap-title AUC (test, subset)": pooled_auc(test.dropna(subset=[f"swap_{L}"]), f"swap_{L}")})
    by_layer = pd.DataFrame(rows)
    best = by_layer.loc[by_layer["tune AUC (out of fold)"].idxmax(), "layer"]
    lines += ["Probe by depth (hidden_states index; 64 = after the final norm):", "",
              by_layer.to_markdown(index=False, floatfmt=".3f"), "", f"Layer chosen on tune: {best}.", ""]
    cands["probe"] = cands[f"probe_{best}"]
    combos = {"count + reverse": ["log_count", "rev_pmi"], "count + probe": ["log_count", "probe"],
              "count + reverse + probe": ["log_count", "rev_pmi", "probe"]}
    for name, feats in combos.items():
        ok = cands.dropna(subset=feats)
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(
            ok[ok.split == "tune"][feats], ok[ok.split == "tune"].is_true)
        cands.loc[ok.index, name] = model.predict_proba(ok[feats])[:, 1]
    test = cands[cands.split == "test"]
    sub = test.dropna(subset=["count + reverse + probe"])
    table = [{"score": s, "test AUC": pooled_auc(sub, col), "top-1": top1(sub, col)}
             for s, col in (("sample count", "count"), ("authors to title (rev PMI)", "rev_pmi"),
                            (f"probe (layer {best})", "probe"), *((k, k) for k in combos))]
    lines += [f"Test candidates ({sub.paper_id.nunique():,} papers):", "",
              pd.DataFrame(table).to_markdown(index=False, floatfmt=".3f"), ""]
    # paired bootstrap of the AUC gain from adding the probe
    rng = np.random.default_rng(0)
    pids = sub.paper_id.unique()
    per_paper = {pid: g for pid, g in sub.groupby("paper_id")}

    def pair_counts(g, col):
        pos, neg = g.loc[g.is_true, col].to_numpy(), g.loc[~g.is_true, col].to_numpy()
        if not (len(pos) and len(neg)):
            return 0.0, 0.0
        d = pos[:, None] - neg[None, :]
        return (d > 0).sum() + 0.5 * (d == 0).sum(), d.size
    pc = {k: np.array([pair_counts(per_paper[p], k) for p in pids]) for k in ("count + reverse", "count + reverse + probe")}
    boots = []
    for _ in range(1000):
        idx = rng.integers(0, len(pids), len(pids))
        a = pc["count + reverse + probe"][idx].sum(0)
        b = pc["count + reverse"][idx].sum(0)
        boots.append(a[0] / a[1] - b[0] / b[1])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    diff = pooled_auc(sub, "count + reverse + probe") - pooled_auc(sub, "count + reverse")
    lines += [f"Adding the probe to count + reverse: AUC {diff:+.3f} [{lo:+.3f}, {hi:+.3f}] (paper bootstrap).", ""]
    # team unit: threshold rule with and without the probe
    n_gt = {pid: len(gt_names(c["gt"][pid])) for pid in c["ids"]}

    def mhu_keep(g, keep):
        hits = g.gt_index.to_numpy()[keep]
        m = len({int(x) for x in hits if x >= 0})
        return m, int(keep.sum()) - m, n_gt[g.paper_id.iat[0]] - m

    def rule(g, col, theta):
        g = g.sort_values(col, ascending=False)
        keep = g[col].to_numpy() >= theta
        if len(keep):
            keep[0] = True
        return g, keep

    out = {}
    for col in ("count + reverse", "count + reverse + probe"):
        groups_by = {pid: g for pid, g in cands.dropna(subset=[col]).groupby("paper_id")}
        thetas = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6]
        tune_ids = [p for p in c["tune"] if p in groups_by]

        def mean_hr2(theta):
            return np.mean([hr2(*mhu_keep(*rule(groups_by[p], col, theta))) for p in tune_ids])
        th = min(thetas, key=mean_hr2)
        rows = {}
        for pid in c["test"]:
            if pid not in groups_by:
                rows[pid] = (0, 0, n_gt[pid], 0.0)
                continue
            g, keep = rule(groups_by[pid], col, th)
            s = score_answer(c["gt"][pid], "; ".join(g.name[keep].tolist()))
            m, h, u = s["n_match"], s["n_hal"], s["n_unretr"]
            rows[pid] = (m, h, u, 1 - hr2(m, h, u))
        out[col] = (th, pd.DataFrame.from_dict(rows, orient="index", columns=["m", "h", "u", "recall"]))
    a_th, a = out["count + reverse"]
    b_th, b = out["count + reverse + probe"]
    lines += [f"Team unit (test), threshold rule with top 1 always: count + reverse at p >= {a_th}, "
              f"with the probe at p >= {b_th}:", ""]
    trs = []
    for g, gids in groups(c["test"]).items():
        trs.append({"papers": g, "n": len(gids), "recall %, count + reverse": 100 * a.loc[gids, "recall"].mean(),
                    "recall %, + probe": 100 * b.loc[gids, "recall"].mean(),
                    "gain": fmt_gain(paired(b["recall"], a["recall"], gids)),
                    "invented / 100, count + reverse": 100 * a.loc[gids, "h"].mean(),
                    "invented / 100, + probe": 100 * b.loc[gids, "h"].mean()})
    lines += [pd.DataFrame(trs).to_markdown(index=False, floatfmt=".1f"), ""]
    out_dir = run5 / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "session5_probe.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
