"""Session 5, part D: do the main findings hold on newer open models?

    python tools/analyze_session5_new.py [run5_dir]     (default data/outputs/s5)

For each model with outputs (Qwen3-32B from sessions 1, 4 and 5; from colab/session5_new.py, Qwen3-32B
in FP8 on an A100, Gemma 4 31B and Qwen3.8-27B), on the 6,374 test papers:
    recall (1 - HR2, %) of one greedy answer, with the paper's chat prompt and with bib3, and the
        gain of bib3 over chat, paired by paper; true and invented names per 100 papers
    the L1 multiple choice: known (true list in >= 3 of 4 orders) with the real title, with the
        title hidden and with another paper's title (1,023-paper subset), and with a fake title
    held but not recalled: known at L1 and no true author in the chat answer
    the fake-title check: recall with a fake same-topic title, against the real title
    for the FP8 run, its agreement with the bf16 answers (identical answers, recall difference)
A model whose MC ran on the 1,023-paper subset only has the all-papers MC columns blank: the subset
columns compare every model on the same 716 test papers. A run still in progress shows what exists.
Writes <run5>/analysis/session5_new.md.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

from s5_common import ROOT, RUN1, S4ALL, context, fmt_gain, greedy_answers, groups, paired, scored_frame

from gts.formats import full_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402


def won_by_condition(paths: list[Path], items: dict) -> dict[str, pd.Series]:
    won = defaultdict(lambda: defaultdict(int))
    seen = defaultdict(set)
    for path in paths:
        for r in read_chunks(path):
            it = items.get(r["item_id"])
            if it is None or not r["letter_logprobs"]:
                continue
            cond = it["condition"]
            seen[cond].add(it["paper_id"])
            won[cond][it["paper_id"]] += max(r["letter_logprobs"], key=r["letter_logprobs"].get) == it["correct_label"]
    return {k: pd.Series({p: won[k][p] for p in seen[k]}, dtype=float) for k in won}


def variant_answers(path: Path, fmt: str) -> dict[str, str]:
    return {r["paper_id"]: full_answer(fmt, r["texts"][0]) for r in read_chunks(path)}


def share(flags: pd.Series, ids: list[str]) -> float | None:
    """Mean of a 0/1 series over ids; None when it covers under 99% of them (an MC run on the
    subset only, or a part not run yet)."""
    have = [p for p in ids if p in flags.index]
    return float(flags.loc[have].astype(float).mean()) if have and len(have) >= 0.99 * len(ids) else None


def main(run5: str = "data/outputs/s5"):
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    c = context()
    test = c["test"]
    items = {it["item_id"]: it for it in read_items(MC_ITEMS_DIR / "real_team.jsonl.gz")}
    fake_items = {k.replace("|standard|", "|title_fake|"): v | {"condition": "title_fake"}
                  for k, v in items.items() if "|standard|" in k}
    models = {"Qwen3-32B": {"chat": RUN1 / "greedy", "bib3": S4ALL / "gen4all_bib3_greedy",
                            "mc": [RUN1 / "mc_real_team", run5 / "s5_mc_fake"],
                            "fake_chat": run5 / "s5_fake_chat0_greedy", "fake_bib3": run5 / "s5_fake_bib3_greedy",
                            "para_chat": run5 / "s5_para_chat0_greedy", "para_bib3": run5 / "s5_para_bib3_greedy"}}
    for tag, name in (("qwen32_fp8", "Qwen3-32B (FP8)"),
                      ("gemma4", "Gemma 4 31B"), ("gemma4_fp8", "Gemma 4 31B (FP8)"), ("gemma4_int4", "Gemma 4 31B (QAT int4)"),
                      ("qwen38", "Qwen3.8-27B"), ("qwen38_fp8", "Qwen3.8-27B (FP8)"), ("qwen38_int4", "Qwen3.8-27B (int4)")):
        m = {"chat": run5 / f"s5n_{tag}_chat0_greedy", "bib3": run5 / f"s5n_{tag}_bib3_greedy",
             "mc": [run5 / f"s5n_{tag}_mc_real_team", run5 / f"s5n_{tag}_mc_subset", run5 / f"s5n_{tag}_mc_fake"],
             "fake_chat": run5 / f"s5n_{tag}_fake_chat0_greedy", "fake_bib3": run5 / f"s5n_{tag}_fake_bib3_greedy",
             "para_chat": run5 / f"s5n_{tag}_para_chat0_greedy", "para_bib3": run5 / f"s5n_{tag}_para_bib3_greedy"}
        if any(p.exists() for v in m.values() for p in (v if isinstance(v, list) else [v])):
            models[name] = m
    lines = ["# Session 5, part D: the main findings on newer open models", ""]
    subset = {it["paper_id"] for it in items.values() if it["condition"] == "title_hidden"}
    subset_test = [p for p in test if p in subset]
    summary = []
    for name, m in models.items():
        chat = scored_frame(greedy_answers(m["chat"], "chat0")) if m["chat"].exists() else None
        bib = scored_frame(greedy_answers(m["bib3"], "bib3")) if m["bib3"].exists() else None
        mc = won_by_condition([p for p in m["mc"] if p.exists()], items | fake_items)
        known = mc.get("standard", pd.Series(dtype=float)) >= 3
        held = known & (chat["m"].reindex(known.index) == 0) if chat is not None else pd.Series(dtype=bool)
        row = {"model": name}
        for col, frame, fmt in (("chat", chat, "chat0"), ("bib3", bib, "bib3")):
            if frame is not None and share(frame["recall"], test) is not None:
                row |= {f"recall {col} %": 100 * frame.loc[test, "recall"].mean(),
                        f"true/100 {col}": 100 * frame.loc[test, "m"].mean(),
                        f"invented/100 {col}": 100 * frame.loc[test, "h"].mean()}
        if "recall chat %" in row and "recall bib3 %" in row:
            row["bib3 - chat"] = fmt_gain(paired(bib["recall"], chat["recall"], test))
        row |= {"known L1": share(known, test), "held, not recalled": share(held, test),
                "known L1, subset": share(known, subset_test), "held, subset": share(held, subset_test),
                "known, title hidden": share(mc["title_hidden"] >= 3, subset) if "title_hidden" in mc else None,
                "known, other title": share(mc["title_swapped"] >= 3, subset) if "title_swapped" in mc else None,
                "known, fake title, subset": share(mc["title_fake"] >= 3, subset_test) if "title_fake" in mc else None}
        summary.append(row)
        lines += [f"## {name}", ""]
        if chat is not None and bib is not None:
            for g, gids in groups(test).items():
                lines.append(f"- {g} ({len(gids):,}): recall chat {100 * chat.loc[gids, 'recall'].mean():.1f}%, "
                             f"bib3 {100 * bib.loc[gids, 'recall'].mean():.1f}%, gain {fmt_gain(paired(bib['recall'], chat['recall'], gids))}")
        elif chat is not None:  # no valid BibTeX answers (Gemma 4: the raw prompt lacked the BOS token)
            lines.append("- " + "; ".join(f"{g} ({len(gids):,}): recall chat {100 * chat.loc[gids, 'recall'].mean():.1f}%"
                                          for g, gids in groups(test).items()))
        # the same model in bf16: how much do the quantized weights change the answers?
        bf16 = {"Qwen3-32B (FP8)": ("Qwen3-32B", "FP8"), "Qwen3.8-27B (int4)": ("Qwen3.8-27B", "int4")}
        if name in bf16 and bf16[name][0] in models:
            ref, q = models[bf16[name][0]], bf16[name][1]
            for fmt, col in (("chat0", "chat"), ("bib3", "bib3")):
                if not m[col].exists() or not ref[col].exists():
                    continue
                a8, a16 = greedy_answers(m[col], fmt), greedy_answers(ref[col], fmt)
                ids = [p for p in test if p in a8 and p in a16]
                s8, s16 = scored_frame({p: a8[p] for p in ids}), scored_frame({p: a16[p] for p in ids})
                lines.append(f"- {q} against bf16, {col} ({len(ids):,} test papers): identical answers "
                             f"{sum(a8[p] == a16[p] for p in ids) / len(ids):.3f}; recall {100 * s8['recall'].mean():.1f}% "
                             f"vs {100 * s16['recall'].mean():.1f}%, {fmt_gain(paired(s8['recall'], s16['recall'], ids))}")
            k16 = won_by_condition([p for p in ref["mc"] if p.exists()], items).get("standard", pd.Series(dtype=float)) >= 3
            ids = [p for p in subset_test if p in known.index and p in k16.index]
            if ids:
                lines.append(f"- {q} against bf16, L1 multiple choice ({len(ids):,} test papers of the subset): known "
                             f"{known.loc[ids].mean():.3f} vs {k16.loc[ids].mean():.3f}, same verdict "
                             f"{(known.loc[ids] == k16.loc[ids]).mean():.3f}")
        for kind in ("fake", "para"):
            for fmt, base in (("chat", chat), ("bib3", bib)):
                path = m[f"{kind}_{fmt}"]
                if not path.exists() or base is None:
                    continue
                var = scored_frame(variant_answers(path, "chat0" if fmt == "chat" else "bib3"))
                cells = []
                for g, gids in groups(test).items():
                    gids = [p for p in gids if p in var.index and p in base.index]  # paraphrases: 2,048 papers so far
                    cells.append(f"{g} ({len(gids):,}): {100 * var.loc[gids, 'recall'].mean():.1f}% vs "
                                 f"{100 * base.loc[gids, 'recall'].mean():.1f}%, {fmt_gain(paired(var['recall'], base['recall'], gids))}")
                lines.append(f"- {'fake' if kind == 'fake' else 'paraphrased'} title, {fmt} (variant vs real title, same papers): "
                             + "; ".join(cells))
        if "title_fake" in mc and "standard" in mc:  # the same test papers with both titles (paired)
            kf, kr = (mc["title_fake"] >= 3).astype(float), (mc["standard"] >= 3).astype(float)
            ids = [p for p in test if p in kf.index and p in kr.index]
            hidden = ""
            if "title_hidden" in mc:
                kh = (mc["title_hidden"] >= 3).astype(float)
                hid = [p for p in ids if p in kh.index]
                hidden = (f"; with the title hidden {kh.loc[hid].mean():.3f} on the {len(hid):,} of them in the control "
                          f"subset (real title there {kr.loc[hid].mean():.3f}, fake {kf.loc[hid].mean():.3f})")
            lines.append(f"- L1 multiple choice, {len(ids):,} test papers: known with the fake title {kf.loc[ids].mean():.3f} "
                         f"against {kr.loc[ids].mean():.3f} with the real one, {fmt_gain(paired(kf, kr, ids))} points; "
                         f"known with the real title but not the fake one {((kr.loc[ids] == 1) & (kf.loc[ids] == 0)).mean():.3f}"
                         + hidden)
        lines.append("")
    table = pd.DataFrame(summary).astype(object)
    table = table.where(table.notna(), None)  # blank cells, not "nan"
    lines[2:2] = ["Test papers (6,374). 'known L1' and 'held, not recalled' are on all of them, blank for a model "
                  f"whose MC ran on the 1,023-paper subset only; the subset columns are the {len(subset_test)} test "
                  "papers of that subset, the same for every model; 'title hidden' and 'other title' are on all 1,023 "
                  "subset papers (all splits):", "",
                  table.to_markdown(index=False, floatfmt=".3f", missingval=""), ""]
    out = run5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session5_new.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
