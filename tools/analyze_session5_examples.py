"""Session 5: does the BibTeX result depend on the three example papers?

    python tools/analyze_session5_examples.py [run5_dir]     (default data/outputs/s5)

bib3's three examples (gts.formats.FEWSHOT) were picked by hand. colab/session5.py session5_bib3x() answers
every paper again with bib3 (the same examples, "bib3x0", a control for run-to-run noise) and with three
other sets drawn at random under the same rules (gts.formats.FEWSHOT_ALT, tools/pick_bib3x_examples.py).
On the 6,374 test papers (the example papers are all tune papers): recall = 1 - HR2 (the team's unit), true
and invented names per 100 papers, by group; paired gains against the original examples in the same session,
against the first bib3 run (session 4, 2026-11-18), against the chat prompt's answer and against the best
selector over 50 chat samples (95% bootstrap). Writes <run5>/analysis/session5_examples.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from s5_common import RUN1, ROOT, S4ALL, context, fmt_gain, greedy_answers, groups, paired, scored_frame

from gts.formats import FEWSHOT, FEWSHOT_ALT  # noqa: E402


def main(run5: str = "data/outputs/s5"):
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    c = context()
    test = c["test"]
    sets = {"original examples (bib3x0)": ("bib3", run5 / "s5_bib3x0_greedy")} | {
        f"other set {k[-1]} ({k})": (k, run5 / f"s5_{k}_greedy") for k in FEWSHOT_ALT}
    answers = {name: greedy_answers(path, fmt) for name, (fmt, path) in sets.items() if path.exists()}
    first = greedy_answers(S4ALL / "gen4all_bib3_greedy", "bib3")
    frames = {name: scored_frame(a) for name, a in answers.items()}
    frames["first bib3 run (2026-11-18)"] = scored_frame(first)
    chat = scored_frame(greedy_answers(RUN1 / "greedy", "chat0"))
    per = pd.read_csv(RUN1 / "analysis" / "team_metric_papers.csv.gz", dtype={"paper_id": str})
    sel = per[per.method == "count + reverse, p >= 0.1 (top 1 always) (tuned)"].set_index("paper_id")
    test = [p for p in test if all(p in df.index for df in [*frames.values(), chat, sel])]
    lines = ["# Session 5: bib3 with other example papers", "",
             "Example sets (all tune papers; bib3's own examples are the first row):", ""]
    papers = c["papers"]
    for tag, ex in [("bib3x0", FEWSHOT)] + list(FEWSHOT_ALT.items()):
        cells = [f"{e['title'][:60]} ({e['year']}; {papers.loc[e['paper_id'], 'field']}, "
                 f"{int(papers.loc[e['paper_id'], 'citations'])} citations)" for e in ex]
        lines.append(f"- {tag}: " + "; ".join(cells))
    lines += ["", "Test papers, recall = 1 - HR2 (%), by group, with true and invented names per 100 papers:", ""]
    rows = []
    for name, df in list(frames.items()) + [("chat prompt (reference)", chat)]:
        row = {"answers": name}
        for g, gids in groups(test).items():
            gids = [p for p in gids if p in df.index]
            row[f"{g} (n = {len(gids):,})"] = 100 * df.loc[gids, "recall"].mean()
        row["true / 100"] = 100 * df.loc[[p for p in test if p in df.index], "m"].mean()
        row["invented / 100"] = 100 * df.loc[[p for p in test if p in df.index], "h"].mean()
        rows.append(row)
    lines += [pd.DataFrame(rows).to_markdown(index=False, floatfmt=".1f"), ""]
    base = frames.get("original examples (bib3x0)")
    lines += ["Paired gains on the test papers (points, 95% bootstrap):", ""]
    for name, df in frames.items():
        cells = []
        if base is not None and df is not base:
            cells.append(f"minus the original examples (same session) {fmt_gain(paired(df['recall'], base['recall'], test))}")
        cells.append(f"minus the chat prompt {fmt_gain(paired(df['recall'], chat['recall'], test))}")
        cells.append(f"minus the best selector over 50 chat samples ({100 * sel.loc[test, 'recall'].mean():.1f}%) "
                     f"{fmt_gain(paired(df['recall'], sel['recall'], test))}")
        lines.append(f"- {name}: " + "; ".join(cells))
    if base is not None:  # run-to-run noise: the same prompt, a new session
        a0 = answers["original examples (bib3x0)"]
        ids = [p for p in test if p in a0 and p in first]
        same = np.mean([a0[p] == first[p] for p in ids])
        lines += ["", f"Run-to-run noise: the original examples again against the first bib3 run, {len(ids):,} test papers: "
                      f"identical answers {same:.3f}; recall "
                      f"{fmt_gain(paired(frames['original examples (bib3x0)']['recall'], frames['first bib3 run (2026-11-18)']['recall'], ids))}"]
        new = [n for n in frames if n.startswith("original") or n.startswith("other")]
        vals = [100 * frames[n].loc[test, "recall"].mean() for n in new]
        lines.append(f"Spread over the {len(new)} example sets of this session: {min(vals):.1f}% to {max(vals):.1f}% "
                     f"(mean {np.mean(vals):.2f}, SD {np.std(vals, ddof=1):.2f})")
    out = run5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session5_examples.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
