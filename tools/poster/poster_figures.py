"""Charts for the poster (docs/poster/poster.html), written as SVG to docs/poster/figs/.

    python tools/poster/poster_figures.py

Every number is copied from an analysis file, named next to it; nothing is computed here. Recall is
1 - HR2 on the 6,374 test papers. Sizes are in inches at the poster's print size (48 x 36 in), so
an SVG shown at its own width keeps its font sizes in points.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "docs" / "poster" / "figs"

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
GRAY, BLUE, ORANGE, AQUA, LIGHT = "#9a9a9a", "#257de0", "#f47230", "#00b894", "#cfcfcf"
TRACK = "#cce3fd"  # the lightest step of the blue ramp: a meter's unfilled track

plt.rcParams.update({
    "font.family": "Segoe UI", "svg.fonttype": "none", "font.size": 24, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.linewidth": 1.0, "xtick.major.size": 0, "ytick.major.size": 0, "svg.hashsalt": "poster",
})


def axes_in(fig, left, bottom, width, height):
    """Axes placed in inches from the figure's lower-left corner."""
    w, h = fig.get_size_inches()
    return fig.add_axes([left / w, bottom / h, width / w, height / h])


def radius_units(ax, radius_in):
    """A radius in inches as (x units, y units) of the axes' data."""
    fig = ax.figure
    pos = ax.get_position()
    w_in, h_in = pos.width * fig.get_figwidth(), pos.height * fig.get_figheight()
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    return radius_in * abs(x1 - x0) / w_in, radius_in * abs(y1 - y0) / h_in


def hbar(ax, y, value, height, color, radius_in=0.07):
    """A horizontal bar from 0: rounded at the data end, square at the baseline."""
    rx, ry = radius_units(ax, radius_in)
    rx = min(rx, value / 2)
    ax.add_patch(FancyBboxPatch((0, y - height / 2), value, height, boxstyle=f"round,pad=0,rounding_size={rx}",
                                mutation_aspect=ry / rx, linewidth=0, facecolor=color, zorder=3))
    ax.add_patch(Rectangle((0, y - height / 2), min(value, 2 * rx), height, linewidth=0, facecolor=color, zorder=3))


def vbar(ax, x, value, width, color, radius_in=0.07):
    """A column from 0: rounded at the top, square at the baseline."""
    rx, ry = radius_units(ax, radius_in)
    ry = min(ry, value / 2)
    ax.add_patch(FancyBboxPatch((x - width / 2, 0), width, value, boxstyle=f"round,pad=0,rounding_size={rx}",
                                mutation_aspect=ry / rx, linewidth=0, facecolor=color, zorder=3))
    ax.add_patch(Rectangle((x - width / 2, 0), width, min(value, 2 * ry), linewidth=0, facecolor=color, zorder=3))


def quiet(ax, grid_axis):
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=1.0, zorder=0)
    ax.set_axisbelow(True)


def grouped_hbars(rows, path, width, label_right, plot_right, slot, extra_col=None, ref=None):
    """Horizontal bars in labelled groups. rows: ("head", text, color) or ("bar", label, value, color, extra,
    bold). label_right / plot_right: inches from the left edge where the row labels end and the plot ends.
    ref: (value, label) for a reference line behind the bars."""
    ys, y = [], 0.0
    for i, r in enumerate(rows):
        if r[0] == "head" and i:
            y += 0.35
        ys.append(y)
        y += 1.0
    top_pad = 0.75 if extra_col is not None else 0.55 if ref is not None else 0.3
    bottom_pad = 0.95
    height = top_pad + bottom_pad + slot * y
    fig = plt.figure(figsize=(width, height))
    plot_left = label_right + 0.2
    ax = axes_in(fig, plot_left, bottom_pad, plot_right - plot_left, slot * y)
    xmax = max(r[2] for r in rows if r[0] == "bar")
    ax.set_xlim(0, xmax * 1.16)
    ax.set_ylim(y - 0.5, -0.5)
    quiet(ax, "x")
    ax.set_yticks([])
    step = 2 if xmax > 6 else 1
    ticks = list(range(0, int(xmax * 1.16) + 1, step))
    ax.set_xticks(ticks, [f"{t}%" if t == ticks[-1] else str(t) for t in ticks])
    ax.tick_params(axis="x", labelsize=22, pad=8)
    lab = blended_transform_factory(fig.dpi_scale_trans, ax.transData)
    for r, yy in zip(rows, ys):
        if r[0] == "head":
            _, text, color = r
            side = 0.26 / slot  # a 0.26-inch square, in rows
            ax.add_patch(Rectangle((0.05, yy - side / 2), 0.26, side, transform=lab, facecolor=color, linewidth=0,
                                   clip_on=False))
            # a white box (the card's colour) so grid and reference lines do not run through the heading
            ax.text(0.42, yy, text, transform=lab, ha="left", va="center", fontsize=24, fontweight="bold", color=INK,
                    zorder=5, bbox=dict(boxstyle="square,pad=0.12", facecolor="white", edgecolor="none"))
            continue
        _, label, value, color, extra, bold = r
        hbar(ax, yy, value, 0.62, color)
        weight = "bold" if bold else "normal"
        ax.text(label_right, yy, label, transform=lab, ha="right", va="center", fontsize=24, color=INK,
                fontweight=weight)
        ax.text(value + xmax * 0.02, yy, f"{value:.1f}%", ha="left", va="center", fontsize=24, color=INK,
                fontweight=weight, zorder=4)
        if extra_col is not None and extra is not None:
            ax.text(width - 0.1, yy, f"{extra:,}", transform=lab, ha="right", va="center", fontsize=22, color=INK2)
    if extra_col is not None:
        fig.text((width - 0.1) / width, 1 - 0.32 / height, extra_col, ha="right", va="center", fontsize=20, color=INK2)
    if ref is not None:
        value, text = ref
        ax.axvline(value, color=INK2, linewidth=1.3, zorder=2)
        ax.text(value, -0.62, text, ha="center", va="bottom", fontsize=20, color=INK2)
    ax.set_xlabel("recall (%)", fontsize=22, labelpad=10)
    fig.savefig(path, transparent=True)
    plt.close(fig)
    return ax


def hero(path):
    """Qwen3-32B, everything tried. Recall and invented names per 100 papers from
    data/outputs/s4all/analysis/session4_full.md (chat, chat3, list3, bib0, bib3, the 50-sample rules incl. the
    expected-score rule that keeps more names, thinking),
    s5/analysis/session5_bibchat.md (bib3chat), s5_a100/analysis/session5_probe.md (+ probe),
    s5/analysis/agree.md (votes, k = 2), g4_bf16/analysis/team_metric.md (self-consistency: the most
    frequent of 50 sampled lists), s5/analysis/session5_combined.md (first author first, best combination,
    oracle)."""
    rows = [
        ("head", "Ask in chat · 1 answer", GRAY),
        ("bar", "Chat question (baseline)", 3.1, GRAY, 516, False),
        ("bar", "Chat + 3 examples", 3.5, GRAY, 490, False),
        ("bar", "Thinking mode", 4.2, GRAY, 331, False),
        ("bar", "BibTeX asked in chat", 3.8, GRAY, 188, False),
        ("head", "Generate-then-select · 50 samples", BLUE),
        ("bar", "Self-consistency", 3.6, BLUE, 493, False),
        ("bar", "Count + reverse check", 4.7, BLUE, 113, False),
        ("bar", "Count + reverse + probe", 5.2, BLUE, 103, False),
        ("bar", "Count + reverse, more names", 5.0, BLUE, 423, False),
        ("head", "Ask as raw text · 1 answer", ORANGE),
        ("bar", "Publication list", 4.2, ORANGE, 322, False),
        ("bar", "BibTeX, no examples", 4.9, ORANGE, 1212, False),
        ("bar", "BibTeX, 3 examples", 5.6, ORANGE, 436, True),
        ("head", "Combine signals", AQUA),
        ("bar", "Votes of 5 formats", 5.5, AQUA, 149, False),
        ("bar", "First author first", 6.2, AQUA, 431, False),
        ("bar", "Best combination", 6.6, AQUA, 460, False),
        ("head", "Ceiling · picks with the answer key", LIGHT),
        ("bar", "Best first author", 9.0, LIGHT, None, False),
    ]
    grouped_hbars(rows, path, width=11.0, label_right=4.5, plot_right=9.45, slot=0.41,
                  extra_col="invented names\nper 100 papers", ref=(3.1, "chat baseline"))


def gemma(path):
    """Gemma 4 31B. Recall from data/outputs/s5/analysis/session5_bibchat.md."""
    rows = [
        ("head", "Chat version", GRAY),
        ("bar", "Chat question", 1.6, GRAY, None, False),
        ("bar", "BibTeX asked in chat", 2.1, GRAY, None, False),
        ("head", "Base version (before chat tuning)", ORANGE),
        ("bar", "Publication list", 4.3, ORANGE, None, False),
        ("bar", "BibTeX, no examples", 9.0, ORANGE, None, False),
        ("bar", "BibTeX, 3 examples", 10.4, ORANGE, None, True),
    ]
    grouped_hbars(rows, path, width=10.75, label_right=4.1, plot_right=10.55, slot=0.46,
                  ref=(5.6, "Qwen3-32B, BibTeX: 5.6%"))


def fake(path):
    """Qwen3-32B (8-bit weights), real against fake title, drawn as two meters (share kept; the track is 100%).
    Multiple choice: 716 test papers of the control subset, data/outputs/s5/analysis/session5_new.md
    (0.728 -> 0.642); true names per 100 test papers in the BibTeX answer, recomputed for the poster
    (22.07 -> 9.48, as in RESULTS.md 10A)."""
    rows = [("Picks the true author list in multiple choice", "72.8% of papers  →  64.2% with the fake title", 88.2),
            ("Names true authors in its BibTeX answer", "22.1 per 100 papers  →  9.5 with the fake title", 42.9)]
    fig = plt.figure(figsize=(10.75, 2.75))
    ax = axes_in(fig, 0.02, 0.05, 10.7, 2.65)
    ax.set_xlim(0, 121)
    ax.set_ylim(2.0, 0.0)
    ax.axis("off")
    for i, (label, sub, value) in enumerate(rows):
        y = i * 1.0
        ax.text(0, y + 0.14, label, ha="left", va="center", fontsize=24, fontweight="bold", color=INK)
        ax.text(0, y + 0.43, sub, ha="left", va="center", fontsize=21, color=INK2)
        hbar(ax, y + 0.74, 100, 0.26, TRACK)
        hbar(ax, y + 0.74, value, 0.26, BLUE)
        ax.text(102.5, y + 0.74, f"{value:.0f}% kept", ha="left", va="center", fontsize=25, fontweight="bold",
                color=INK, zorder=4)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def bands(path):
    """Recall by citation band, Qwen3-32B (test papers: 2,795 / 2,240 / 1,339). Chat and BibTeX:
    data/outputs/s4all/analysis/session4_full.md; count + reverse check over 50 samples:
    s5_a100/analysis/session5_probe.md; best combination: s5/analysis/session5_combined.md."""
    groups = ["cited 0–32 times\n2,795 papers", "cited 33–512 times\n2,240 papers", "cited 513+ times\n1,339 papers"]
    series = [("Chat question", GRAY, [0.4, 1.9, 10.9]),
              ("Count + reverse check", BLUE, [0.9, 3.3, 15.1]),
              ("BibTeX, 3 examples", ORANGE, [0.7, 3.9, 18.7]),
              ("Best combination", AQUA, [0.7, 4.7, 22.3])]
    fig = plt.figure(figsize=(11.0, 3.25))
    ax = axes_in(fig, 0.8, 0.88, 10.1, 2.15)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(0, 26)
    quiet(ax, "y")
    ax.set_yticks([0, 10, 20], ["0", "10", "20%"])
    ax.set_xticks([0, 1, 2], groups)
    ax.tick_params(axis="x", labelsize=21, pad=8, labelcolor=INK)
    ax.tick_params(axis="y", labelsize=21, pad=6)
    w, gap = 0.17, 0.035
    for j, (_, color, vals) in enumerate(series):
        for i, v in enumerate(vals):
            x = i + (j - 1.5) * (w + gap)
            vbar(ax, x, v, w, color, radius_in=0.06)
            ax.text(x, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=19, color=INK, zorder=4)
    # the legend sits in the empty space above the low bars of the first two groups
    handles = [Rectangle((0, 0), 1, 1, facecolor=c, linewidth=0) for _, c, _ in series]
    leg = ax.legend(handles, [n for n, _, _ in series], loc="upper left", fontsize=20, frameon=True,
                    facecolor="white", edgecolor="none", framealpha=1.0, borderaxespad=0.1, borderpad=0.2,
                    handlelength=0.9, handleheight=0.9, handletextpad=0.5, labelspacing=0.3)
    for text in leg.get_texts():
        text.set_color(INK)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def votes(path):
    """Share of names that are true authors by the number of the five formats naming them (test),
    data/outputs/s5/analysis/agree.md."""
    k = [1, 2, 3, 4, 5]
    share = [1.5, 7.7, 17.3, 47.4, 64.2]
    names = [78561, 8257, 1785, 529, 274]
    fig = plt.figure(figsize=(9.7, 3.55))
    ax = axes_in(fig, 1.15, 1.22, 8.35, 2.18)
    ax.set_xlim(0.4, 5.6)
    ax.set_ylim(0, 75)
    quiet(ax, "y")
    ax.set_yticks([0, 25, 50, 75], ["0", "25", "50", "75%"])
    ax.tick_params(axis="y", labelsize=21, pad=6)
    ax.set_xticks(k, [f"{a} of 5\n{b:,}" for a, b in zip(k, names)])
    ax.tick_params(axis="x", labelsize=21, pad=8, labelcolor=INK)
    for x, s in zip(k, share):
        vbar(ax, x, s, 0.4, BLUE)
        ax.text(x, s + 2.0, f"{s:.1f}%", ha="center", va="bottom", fontsize=23, color=INK, zorder=4)
    ax.set_ylabel("true authors", fontsize=21, labelpad=8)
    ax.set_xlabel("formats naming the person, and how many such names", fontsize=21, labelpad=8)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def probe(path):
    """Within-paper AUC of the linear probe by layer, own title (6,374 test papers) against another paper's title
    (716 test papers of the subset), and the sample count; data/outputs/s5_a100/analysis/session5_probe.md."""
    layers = [8, 16, 24, 32, 40, 48, 56, 64]
    own = [0.585, 0.656, 0.690, 0.688, 0.731, 0.780, 0.738, 0.728]
    other = [0.572, 0.590, 0.567, 0.558, 0.533, 0.508, 0.568, 0.545]
    fig = plt.figure(figsize=(9.7, 3.95))
    ax = axes_in(fig, 1.15, 0.92, 6.15, 2.85)
    ax.set_xlim(4, 68)
    ax.set_ylim(0.42, 0.82)
    quiet(ax, "y")
    ax.set_xticks(layers, [str(v) for v in layers])
    ax.set_yticks([0.5, 0.6, 0.7, 0.8], ["0.5", "0.6", "0.7", "0.8"])
    ax.tick_params(labelsize=22, pad=6)
    ax.axhline(0.744, color=INK2, linewidth=1.2, zorder=2)
    ax.text(5, 0.751, "count of samples: 0.744", ha="left", va="bottom", fontsize=20, color=INK2)
    ax.axhline(0.5, color=AXIS, linewidth=1.2, zorder=1)
    ax.text(5, 0.493, "chance", ha="left", va="top", fontsize=20, color=INK2)
    ax.plot(layers, other, color=GRAY, linewidth=3, marker="o", markersize=10, markeredgecolor="white",
            markeredgewidth=2, zorder=3, label="another paper's title")
    ax.plot(layers, own, color=BLUE, linewidth=3, marker="o", markersize=10, markeredgecolor="white",
            markeredgewidth=2, zorder=4, label="the paper's own title")
    ax.text(48, 0.792, "0.780", ha="center", va="bottom", fontsize=24, fontweight="bold", color=INK)
    ax.text(48, 0.493, "0.508", ha="center", va="top", fontsize=22, color=INK2)
    lab = blended_transform_factory(fig.dpi_scale_trans, ax.transData)
    ax.text(7.5, own[-1], "own title", transform=lab, ha="left", va="center", fontsize=22, color=INK)
    ax.text(7.5, other[-1], "another paper's\ntitle", transform=lab, ha="left", va="center", fontsize=22,
            color=INK)
    ax.set_xlabel("layer of Qwen3-32B (of 64)", fontsize=22, labelpad=8)
    ax.set_ylabel("ranking AUC", fontsize=22, labelpad=8)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hero(OUT / "hero_qwen.svg")
    gemma(OUT / "gemma.svg")
    fake(OUT / "fake_titles.svg")
    bands(OUT / "bands.svg")
    votes(OUT / "votes.svg")
    probe(OUT / "probe.svg")
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
