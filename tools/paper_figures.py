"""Figures for the generate-then-select part of the team report (docs/paper/figures/*.pdf).

    python tools/paper_figures.py [gap ladder reach formats]   (no argument: all four)

Colours are slots 1-3 of the dataviz reference palette (validated all-pairs on white);
text stays in ink greys. Aqua is below 3:1 on white, so its line is labelled directly.
"""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from analyze_session3 import LADDER, auc, mc_frame, option_probs  # noqa: E402
from gts.data import BIN_LABELS  # noqa: E402

ANALYSIS = ROOT / "data" / "outputs" / "g4_bf16" / "analysis"
RUNS = {1: ROOT / "data/outputs/g4_bf16", 2: ROOT / "data/outputs/s2", 3: ROOT / "data/outputs/s3"}
S4ALL = ROOT / "data" / "outputs" / "s4all"
OUT = ROOT / "docs" / "paper" / "figures"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED, GRID, BASE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
COL_W = 3.33  # inches, one ACM sigconf column

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 7,
    "axes.edgecolor": BASE, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "axes.titlesize": 7.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.5,
    "xtick.color": BASE, "ytick.color": BASE, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
    "legend.fontsize": 6.5, "pdf.fonttype": 42,
})


def bin_ticks(ax):
    ax.set_xticks(range(len(BIN_LABELS)))
    ax.set_xticklabels(BIN_LABELS, rotation=45, ha="right", rotation_mode="anchor", fontsize=6)
    ax.set_xlabel("citations of the paper (bin)")


def orders_won() -> dict[str, pd.Series]:
    """Per level: the number of orders (0-4) in which each paper's true list is chosen, standard items."""
    won = {}
    for lvl, name, session in LADDER:
        df = mc_frame(RUNS[session], name)
        if df is not None:
            won[lvl] = df[df.condition == "standard"].groupby("paper_id").correct.sum()
    return won


def fig_gap(won: dict[str, pd.Series]) -> None:
    papers = pd.read_csv(ANALYSIS / "papers.csv", dtype={"paper_id": str}).set_index("paper_id")
    hard = ["L1", "L2", "L3", "L3t", "L4", "L5"]
    df = pd.DataFrame({"bin": papers.citation_bin,
                       "l1": won["L1"].reindex(papers.index) >= 3,
                       "all": pd.concat([won[l].reindex(papers.index) >= 3 for l in hard], axis=1).all(axis=1),
                       "recalled": papers.hr2 <= 0.5})
    by = df.groupby("bin")[["l1", "all", "recalled"]].mean().reindex(BIN_LABELS)
    by.rename_axis("citation_bin").to_csv(ANALYSIS / "session3_gap_by_bin.csv")  # also read by the slide build
    fig, ax = plt.subplots(figsize=(COL_W, 2.25))
    x = np.arange(len(BIN_LABELS))
    ax.axhline(0.157, color=MUTED, lw=0.7)
    ax.text(0.1, 0.175, "floor: another paper's title (L1)", color=MUTED, fontsize=5.8, va="bottom")
    series = [("l1", BLUE, "recognized, team test (L1)"), ("all", ORANGE, "recognized at every level"),
              ("recalled", AQUA, "recalled (HR2 ≤ 0.5)")]
    for col, color, label in series:
        ax.plot(x, by[col], color=color, lw=1.3, marker="o", ms=2.6, mec="white", mew=0.6, label=label)
    for col, color, _ in series:
        ax.text(x[-1] + 0.25, by[col].iloc[-1], f"{by[col].iloc[-1]:.2f}", color=INK2, fontsize=5.8, va="center")
    ax.set_ylim(0, 1.05)
    ax.set_xlim(-0.4, len(BIN_LABELS) - 0.1)
    ax.set_ylabel("share of papers")
    bin_ticks(ax)
    ax.legend(loc="upper left", handlelength=1.6, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "gap_by_bin.pdf")
    plt.close(fig)


def fig_ladder() -> None:
    order = ["L0", "L1", "L2", "L3", "L3t", "L4", "L5", "L4r"]
    rows = {}
    for lvl, name, session in LADDER:
        df = mc_frame(RUNS[session], name)
        if df is None:
            continue
        probs = option_probs(df)
        rows[lvl] = {c: auc(g[0], g[[1, 2, 3]]) for c, g in probs.groupby("condition")}
    fig, ax = plt.subplots(figsize=(COL_W, 2.2))
    x = np.arange(len(order))
    ax.axhline(0.5, color=MUTED, lw=0.7)
    ax.text(len(order) - 0.55, 0.51, "chance", color=MUTED, fontsize=5.8, ha="right", va="bottom")
    std = [rows[l]["standard"] for l in order]
    hid = [rows[l]["title_hidden"] for l in order]
    swp = [rows[l]["title_swapped"] for l in order]
    ax.plot(x, std, ls="none", marker="o", ms=4, color=BLUE, mec="white", mew=0.6, label="paper's own title")
    ax.plot(x, hid, ls="none", marker="o", ms=3.4, color=ORANGE, mec="white", mew=0.6, label="title hidden")
    ax.plot(x, swp, ls="none", marker="o", ms=3.4, color=AQUA, mec="white", mew=0.6, label="another paper's title")
    ax.axvline(len(order) - 1.5, color=GRID, lw=0.6)
    ax.annotate("release\ndesign:\nleaks", xy=(x[-1], swp[-1] - 0.012), xytext=(x[-1], 0.6),
                fontsize=5.8, color=INK2, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5, shrinkA=6))
    ax.set_xticks(x)
    ax.set_xticklabels(order)
    ax.set_xlim(-0.5, len(order) - 0.5)
    ax.set_ylim(0.45, 1.0)
    ax.set_ylabel("pairwise AUC, true vs wrong lists")
    ax.set_xlabel("distractor level")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, handletextpad=0.1, columnspacing=1.0,
              borderaxespad=0.1)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "ladder_auc.pdf")
    plt.close(fig)


def fig_reach() -> None:
    reach = pd.read_csv(ANALYSIS / "reach_by_bin.csv").set_index("citation_bin").reindex(BIN_LABELS)
    fig, ax = plt.subplots(figsize=(COL_W, 2.1))
    x = np.arange(len(BIN_LABELS))
    base = reach.named_by_default_per100.to_numpy()
    extra = reach.net_of_topic_per100.to_numpy()
    ax.bar(x, base, width=0.62, color=BASE, edgecolor="white", linewidth=0.6, label="named by the default answer")
    ax.bar(x, extra, width=0.62, bottom=base, color=BLUE, edgecolor="white", linewidth=0.6,
           label="added by 50 samples (net of topic baseline)")
    for i in (0, len(x) - 1):
        ax.text(x[i], base[i] + extra[i] + 3, f"{base[i] + extra[i]:.0f}", ha="center", fontsize=5.8, color=INK2)
    ax.set_ylabel("true authors per 100 papers")
    bin_ticks(ax)
    ax.set_xlim(-0.6, len(x) - 0.4)
    ax.legend(loc="upper left", handlelength=1.2, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "reach_by_bin.pdf")
    plt.close(fig)


def fig_formats() -> None:
    """Recall by citation bin on the test split: the default answer, count + authors-to-title over 50 chat
    samples (tuned), and one greedy answer to the BibTeX question with three examples (session 4)."""
    from gts.data import load_papers
    from gts.formats import full_answer
    from gts.generate import read_chunks
    from gts.matching import score_answer
    from gts.splits import load_split
    from team_metric import hr2

    release = load_papers()
    gt_str = dict(zip(release.paper_id, release.gt_str))
    split = load_split()
    per = pd.read_csv(ANALYSIS / "team_metric_papers.csv.gz", dtype={"paper_id": str})
    wide = per.pivot(index="paper_id", columns="method", values="recall")
    test = [p for p in wide.index if split.get(p) == "test"]
    bib3 = {}
    for r in read_chunks(S4ALL / "gen4all_bib3_greedy"):
        if split.get(r["paper_id"]) == "test":
            s = score_answer(gt_str[r["paper_id"]], full_answer("bib3", r["texts"][0]))
            bib3[r["paper_id"]] = 1 - hr2(s["n_match"], s["n_hal"], s["n_unretr"])
    df = pd.DataFrame({"default": wide.loc[test, "default answer"],
                       "select": wide.loc[test, "count + reverse, p >= 0.1 (top 1 always) (tuned)"],
                       "bibtex": pd.Series(bib3).reindex(test)})
    assert len(df) == 6374 and df.notna().all().all()
    papers = pd.read_csv(ANALYSIS / "papers.csv", dtype={"paper_id": str}).set_index("paper_id")
    df["bin"] = papers.citation_bin.reindex(test)
    cols = ["default", "select", "bibtex"]
    by = (100 * df.groupby("bin")[cols].mean()).reindex(BIN_LABELS)
    by["n"] = df.groupby("bin").size().reindex(BIN_LABELS)
    rng = np.random.default_rng(0)
    for name, other in (("bibtex_minus_select", "select"), ("bibtex_minus_default", "default")):
        lo, hi = [], []
        for b in BIN_LABELS:
            d = 100 * (df.bibtex - df[other])[df.bin == b].to_numpy()
            boots = d[rng.integers(0, len(d), size=(2000, len(d)))].mean(axis=1)
            lo.append(np.percentile(boots, 2.5))
            hi.append(np.percentile(boots, 97.5))
        by[name] = by.bibtex - by[other]
        by[name + "_lo"], by[name + "_hi"] = lo, hi
    by.rename_axis("citation_bin").to_csv(S4ALL / "analysis" / "formats_by_bin.csv", float_format="%.3f")

    fig, ax = plt.subplots(figsize=(COL_W, 2.2))
    x = np.arange(len(BIN_LABELS))
    series = [("default", MUTED, "default answer (chat prompt)"),
              ("select", BLUE, "count + authors-to-title, 50 chat samples"),
              ("bibtex", ORANGE, "one BibTeX answer after three examples")]
    for col, color, label in series:
        ax.plot(x, by[col], color=color, lw=1.3, marker="o", ms=2.6, mec="white", mew=0.6, label=label)
    for col, color, _ in series:
        ax.text(x[-1] + 0.25, by[col].iloc[-1], f"{by[col].iloc[-1]:.0f}", color=INK2, fontsize=5.8, va="center")
    ax.set_ylim(0, None)
    ax.set_xlim(-0.4, len(BIN_LABELS) - 0.1)
    ax.set_ylabel("recall = 1 − HR2 (%)")
    bin_ticks(ax)
    ax.legend(loc="upper left", handlelength=1.6, borderaxespad=0.2)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "formats_by_bin.pdf")
    plt.close(fig)
    print(by[cols + ["n", "bibtex_minus_select", "bibtex_minus_select_lo", "bibtex_minus_select_hi"]].round(2))


FIGURES = {"gap": lambda: fig_gap(orders_won()), "ladder": fig_ladder, "reach": fig_reach, "formats": fig_formats}


def main(names=()):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names or FIGURES:
        FIGURES[name]()
    print("wrote", sorted(p.name for p in OUT.glob("*.pdf")))


if __name__ == "__main__":
    main(sys.argv[1:])
