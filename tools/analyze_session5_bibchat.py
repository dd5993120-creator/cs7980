"""Session 5: bib3 inside the chat template (bib3chat).

    python tools/analyze_session5_bibchat.py [run5_dir]     (default data/outputs/s5)

Gemma 4 31B's instruction-tuned checkpoint does not continue bib3's raw BibTeX text (2026-12-06, with or without
the BOS token). bib3chat puts bib3's three example entries and the request in the user turn and starts the model's
turn with the paper's entry, up to "author = {" (gts.formats.bibtex_chat_prompt). Qwen3-32B (bf16) answered it too,
where the raw prompt works, to show what the chat changes. On the 6,374 test papers: recall = 1 - HR2 (the team's
unit, %), true and invented names per 100 papers (a placeholder counts as an invented name), by group; the shape of
the answers (stopped at the 96-token limit, names per answer, empty, placeholders such as "Author, Name" or "???",
and how often the other answers name a true author); paired gains (95% bootstrap) against the same model's chat
answer, and for Qwen3-32B
against raw bib3 (the first run, 2026-11-18, and the rerun of 2026-12-06) and the best selector over 50 chat
samples. For Gemma 4 also the fake and paraphrased titles against the real one (part A's test). Qwen3.8-27B
(bf16, raw bib3) is listed for reference. Later on 2026-12-06, since both models mostly write placeholders in
the chat: raw bib3 on Gemma 4's pretrained checkpoint (google/gemma-4-31B, tag gemma4base), which continues raw
text, against the instruction-tuned checkpoint's chat and bib3chat answers (two checkpoints of one model), with
its fake and paraphrased titles. On 2026-12-07 the listing (list3) and BibTeX without examples (bib0) on the
pretrained checkpoint too, to separate the BibTeX format from the checkpoint: against its bib3, against the
instruction-tuned chat answer, and against the same formats on Qwen3-32B (session 4's run on every paper).
Writes <run5>/analysis/session5_bibchat.md.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from s5_common import RUN1, ROOT, S4ALL, context, fmt_gain, greedy_answers, groups, paired, scored_frame

from gts.generate import read_chunks  # noqa: E402
from gts.matching import split_answer  # noqa: E402

HOT = {"513-1024", "1025-2048", "2049-4096", "4097+"}
# A placeholder instead of names ("Author, Name", "Unknown", "???", "author1 and author2", "<author names>", "---"),
# or nothing; "and others" after real names is not one
PLACEHOLDER = re.compile(r"\bnames?\b|first ?name|last ?name|second ?name|sur ?name|\bauthors?\b|\bauthor\d|\bco-?author|"
                         r"unknown|anonymous|insert|\byour|placeholder|\bxxx|\bdoe\b|\?|<|^[-\s/.]*$", re.I)


def raw_field(fmt: str, text: str) -> str:
    """The answer as written: the chat text, or the BibTeX author field up to its closing brace."""
    return text.strip() if fmt.startswith("chat") else text.split("}", 1)[0].strip()


def shape(path: Path, fmt: str, ids: list[str], frame: pd.DataFrame) -> str:
    """Stopped at the length limit, names per answer, empty answers, placeholders (test papers), and how often
    the answers that are not placeholders name a true author."""
    rows = {r["paper_id"]: r for r in read_chunks(path)}
    answers = greedy_answers(path, fmt)
    ids = [p for p in ids if p in rows]
    length = np.mean([rows[p]["finish"][0] == "length" for p in ids])
    # a listing answer is comma-separated ("Last, F." lists too): count its names as the scorer splits them
    names = [split_answer(answers[p]) if fmt == "list3" else [n for n in answers[p].split(";") if n.strip()] for p in ids]
    ph = {p: bool(PLACEHOLDER.search(raw_field(fmt, rows[p]["texts"][0]))) for p in ids}
    hot = [p for p in ids if CONTEXT["bin"][p] in HOT]
    real = [p for p in ids if not ph[p]]
    return (f"{100 * length:.1f}% stop at the length limit; {np.mean([len(n) for n in names]):.2f} names per answer "
            f"(as written, repeats included); {100 * np.mean([not n for n in names]):.1f}% empty; placeholder or empty "
            f"{100 * np.mean(list(ph.values())):.1f}% (at 513+ {100 * np.mean([ph[p] for p in hot]):.1f}%); the other "
            f"{len(real):,} answers name a true author in {100 * (frame.loc[real, 'm'] > 0).mean():.1f}% of cases")


CONTEXT = context()


def main(run5: str = "data/outputs/s5"):
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    c = CONTEXT
    test = c["test"]
    runs = {  # name: (format, directory)
        "Qwen3-32B, chat": ("chat0", RUN1 / "greedy"),
        "Qwen3-32B, bib3 (first run, 11-18)": ("bib3", S4ALL / "gen4all_bib3_greedy"),
        "Qwen3-32B, bib3 (rerun, 12-06)": ("bib3", run5 / "s5_bib3x0_greedy"),
        "Qwen3-32B, bib3chat": ("bib3chat", run5 / "s5n_qwen32_bf16_bib3chat_greedy"),
        "Qwen3-32B, list3": ("list3", S4ALL / "gen4all_list3_greedy"),
        "Qwen3-32B, bib0": ("bib0", S4ALL / "gen4all_bib0_greedy"),
        "Qwen3.8-27B, chat": ("chat0", run5 / "s5n_qwen38_chat0_greedy"),
        "Qwen3.8-27B, bib3": ("bib3", run5 / "s5n_qwen38_bib3_greedy"),
        "Gemma 4 31B, chat": ("chat0", run5 / "s5n_gemma4_chat0_greedy"),
        "Gemma 4 31B, bib3chat": ("bib3chat", run5 / "s5n_gemma4_bib3chat_greedy"),
        "Gemma 4 31B base, bib3": ("bib3", run5 / "s5n_gemma4base_bib3_greedy"),
        "Gemma 4 31B base, list3": ("list3", run5 / "s5n_gemma4base_list3_greedy"),
        "Gemma 4 31B base, bib0": ("bib0", run5 / "s5n_gemma4base_bib0_greedy"),
    }
    runs = {k: v for k, v in runs.items() if v[1].exists()}
    frames = {k: scored_frame(greedy_answers(path, fmt)) for k, (fmt, path) in runs.items()}
    per = pd.read_csv(RUN1 / "analysis" / "team_metric_papers.csv.gz", dtype={"paper_id": str})
    sel = per[per.method == "count + reverse, p >= 0.1 (top 1 always) (tuned)"].set_index("paper_id")
    lines = ["# Session 5: bib3 inside the chat template (bib3chat)", "",
             "Test papers, recall = 1 - HR2 (%), by group, with true and invented names per 100 papers "
             "(a run still missing is left out):", ""]
    rows = []
    for name, df in frames.items():
        ids = [p for p in test if p in df.index]
        row = {"answers": name}
        for g, gids in groups(ids).items():
            row[f"{g} (n = {len(gids):,})"] = 100 * df.loc[gids, "recall"].mean()
        row["true / 100"] = 100 * df.loc[ids, "m"].mean()
        row["invented / 100"] = 100 * df.loc[ids, "h"].mean()
        rows.append(row)
    lines += [pd.DataFrame(rows).to_markdown(index=False, floatfmt=".1f"), "",
              "Shape of the answers (test papers):", ""]
    lines += [f"- {name}: {shape(runs[name][1], runs[name][0], test, frames[name])}" for name in frames]
    lines += ["", "Paired gains on the test papers (points, 95% bootstrap), all papers and by group:", ""]
    pairs = [("Gemma 4 31B, bib3chat", "Gemma 4 31B, chat"),
             ("Qwen3-32B, bib3chat", "Qwen3-32B, chat"),
             ("Qwen3-32B, bib3chat", "Qwen3-32B, bib3 (first run, 11-18)"),
             ("Qwen3-32B, bib3chat", "Qwen3-32B, bib3 (rerun, 12-06)"),
             ("Qwen3.8-27B, bib3", "Qwen3.8-27B, chat"),
             ("Gemma 4 31B base, bib3", "Gemma 4 31B, chat"),
             ("Gemma 4 31B base, bib3", "Gemma 4 31B, bib3chat"),
             ("Gemma 4 31B base, bib3", "Qwen3-32B, bib3 (first run, 11-18)"),
             # 2026-12-07: the format within each checkpoint, and the other raw formats across the two models
             ("Gemma 4 31B base, bib3", "Gemma 4 31B base, list3"),
             ("Gemma 4 31B base, bib3", "Gemma 4 31B base, bib0"),
             ("Gemma 4 31B base, list3", "Gemma 4 31B, chat"),
             ("Gemma 4 31B base, bib0", "Gemma 4 31B, chat"),
             ("Qwen3-32B, bib3 (first run, 11-18)", "Qwen3-32B, list3"),
             ("Qwen3-32B, bib3 (first run, 11-18)", "Qwen3-32B, bib0"),
             ("Gemma 4 31B base, list3", "Qwen3-32B, list3"),
             ("Gemma 4 31B base, bib0", "Qwen3-32B, bib0")]
    for a, b in pairs:
        if a not in frames or b not in frames:
            continue
        ids = [p for p in test if p in frames[a].index and p in frames[b].index]
        cells = [f"{g} {fmt_gain(paired(frames[a]['recall'], frames[b]['recall'], gids))}" for g, gids in groups(ids).items()]
        ratio = frames[a].loc[ids, "m"].sum() / max(frames[b].loc[ids, "m"].sum(), 1)
        lines.append(f"- {a} minus {b} ({len(ids):,}): " + "; ".join(cells) + f"; true names x{ratio:.2f}")
    name = "Qwen3-32B, bib3chat"
    if name in frames:
        ids = [p for p in test if p in frames[name].index and p in sel.index]
        lines.append(f"- {name} minus the best selector over 50 Qwen3-32B chat samples "
                     f"({100 * sel.loc[ids, 'recall'].mean():.1f}%): {fmt_gain(paired(frames[name]['recall'], sel['recall'], ids))}")
    a, b = "Qwen3-32B, bib3chat", "Qwen3-32B, bib3 (rerun, 12-06)"
    if a in runs and b in runs:  # how alike are the chat and raw answers of the same model?
        x, y = greedy_answers(runs[a][1], "bib3chat"), greedy_answers(runs[b][1], "bib3")
        ids = [p for p in test if p in x and p in y]
        lines.append(f"- Qwen3-32B, bib3chat against raw bib3 (rerun): identical answers {np.mean([x[p] == y[p] for p in ids]):.3f}")
    # part A's test on Gemma 4's BibTeX answers: the fake and paraphrased titles against the real one
    for name, tag, fmt in (("Gemma 4 31B, bib3chat", "gemma4", "bib3chat"), ("Gemma 4 31B base, bib3", "gemma4base", "bib3")):
        real = frames.get(name)
        if real is None:
            continue
        lines += ["", f"{name} with part A's fake and paraphrased titles (variant against the real title, "
                      "same test papers):", ""]
        for kind in ("fake", "para"):
            path = run5 / f"s5n_{tag}_{kind}_{fmt}_greedy"
            if not path.exists():
                continue
            var = scored_frame(greedy_answers(path, fmt))
            ids = [p for p in test if p in var.index and p in real.index]
            hot = [p for p in ids if c["bin"][p] in HOT]
            cells = [f"{g} ({len(gids):,}) {100 * var.loc[gids, 'recall'].mean():.1f}% vs {100 * real.loc[gids, 'recall'].mean():.1f}%, "
                     f"{fmt_gain(paired(var['recall'], real['recall'], gids))}" for g, gids in groups(ids).items()]
            lines.append(f"- {'fake' if kind == 'fake' else 'paraphrased'} title: true / 100 {100 * var.loc[ids, 'm'].mean():.1f} "
                         f"against {100 * real.loc[ids, 'm'].mean():.1f} ({var.loc[ids, 'm'].sum() / max(real.loc[ids, 'm'].sum(), 1):.0%}); "
                         f"at 513+ ({len(hot):,}) {100 * var.loc[hot, 'm'].mean():.1f} against {100 * real.loc[hot, 'm'].mean():.1f}; "
                         f"invented / 100 {100 * var.loc[ids, 'h'].mean():.0f} against {100 * real.loc[ids, 'h'].mean():.0f}; recall: "
                         + "; ".join(cells))
            lines.append(f"  shape: {shape(path, fmt, ids, var)}")
    out = run5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session5_bibchat.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
