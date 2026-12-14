"""Session 5, no new generation: do the five question formats agree on true authors?

    python tools/analyze_session5_agree.py

Every paper has one greedy answer in five formats (session 1's chat prompt, and session 4's chat
with examples, listing, BibTeX and BibTeX with examples). A name's vote is the number of formats
whose answer names it (merged on surname and first initial; bib0's "<NAME>" placeholders are
dropped). The question: is agreement across formats a free selector? Rules, with k chosen on the
tune split for recall:
    vote >= k              the names at least k formats agree on
    bib3 + (vote >= k)     bib3's answer plus the agreed names it lacks
    bib3 & (vote >= k)     bib3's names that at least k formats name
Writes data/outputs/s5/analysis/agree.md.
"""

from __future__ import annotations

from collections import Counter

import pandas as pd

from s5_common import RUN1, ROOT, S4ALL, context, fmt_gain, greedy_answers, groups, paired, scored_frame

from gts.matching import name_key, split_answer  # noqa: E402

FORMATS = {"chat0": RUN1 / "greedy", "chat3": S4ALL / "gen4all_chat3_greedy", "list3": S4ALL / "gen4all_list3_greedy",
           "bib3": S4ALL / "gen4all_bib3_greedy", "bib0": S4ALL / "gen4all_bib0_greedy"}


def names_of(answer: str) -> list[tuple[tuple[str, str], str]]:
    out, seen = [], set()
    for raw in split_answer(answer):
        if "<" in raw or ">" in raw:
            continue
        key = name_key(raw)
        if key[0] and key not in seen:
            seen.add(key)
            out.append((key, " ".join(raw.split())))
    return out


def main():
    c = context()
    answers = {f: greedy_answers(path, f) for f, path in FORMATS.items()}
    ids = [p for p in c["ids"] if all(p in answers[f] for f in FORMATS)]
    lists = {p: {f: names_of(answers[f][p]) for f in FORMATS} for p in ids}
    votes = {p: Counter(k for f in FORMATS for k, _ in lists[p][f]) for p in ids}
    surface = {}
    for p in ids:
        forms = {}
        for f in FORMATS:
            for k, raw in lists[p][f]:
                forms.setdefault(k, Counter())[raw] += 1
        surface[p] = {k: v.most_common(1)[0][0] for k, v in forms.items()}

    def rule(kind: str, k: int) -> dict[str, str]:
        out = {}
        for p in ids:
            agreed = [key for key, v in votes[p].items() if v >= k]
            bib = [key for key, _ in lists[p]["bib3"]]
            if kind == "vote":
                keep = agreed
            elif kind == "bib3+":
                keep = bib + [key for key in agreed if key not in bib]
            else:
                keep = [key for key in bib if votes[p][key] >= k]
            out[p] = "; ".join(surface[p][key] for key in keep)
        return out

    base = {f: scored_frame({p: answers[f][p] for p in ids}) for f in ("chat0", "bib3")}
    tune = [p for p in c["tune"] if p in set(ids)]
    test = [p for p in c["test"] if p in set(ids)]
    lines = ["# Session 5: agreement across the five question formats (no new generation)", "",
             f"{len(ids):,} papers; recall = 1 - HR2 (%); k chosen on the {len(tune):,} tune papers, reported on "
             f"the {len(test):,} test papers; gains are paired against bib3's greedy answer (95% bootstrap).", ""]
    # how often an agreed name is true
    rows = []
    for p in test:
        gt_keys = {name_key(n) for n in split_answer(c["gt"][p])}
        for key, v in votes[p].items():
            rows.append({"vote": v, "true": key in gt_keys})
    share = pd.DataFrame(rows).groupby("vote")["true"].agg(["mean", "size"])
    lines += ["Share of names that are true authors, by the number of formats naming them (test):", "",
              share.rename(columns={"mean": "true share", "size": "names"}).to_markdown(floatfmt=".3f"), ""]
    best = {}
    table = []
    for kind in ("vote", "bib3+", "bib3&"):
        scored = {k: scored_frame(rule(kind, k)) for k in (2, 3, 4, 5)}
        k_best = max(scored, key=lambda k: scored[k].loc[tune, "recall"].mean())
        best[kind] = (k_best, scored[k_best])
        for k, df in scored.items():
            table.append({"rule": kind, "k": k, "tune recall %": 100 * df.loc[tune, "recall"].mean(),
                          "test recall %": 100 * df.loc[test, "recall"].mean(),
                          "true / 100": 100 * df.loc[test, "m"].mean(), "invented / 100": 100 * df.loc[test, "h"].mean()})
    for f, df in base.items():
        table.append({"rule": f"{f} greedy", "k": None, "tune recall %": 100 * df.loc[tune, "recall"].mean(),
                      "test recall %": 100 * df.loc[test, "recall"].mean(),
                      "true / 100": 100 * df.loc[test, "m"].mean(), "invented / 100": 100 * df.loc[test, "h"].mean()})
    lines += ["All rules:", "", pd.DataFrame(table).to_markdown(index=False, floatfmt=".1f"), ""]
    lines += ["Tuned rules against bib3's greedy answer, by group (test):", ""]
    for kind, (k, df) in best.items():
        cells = [f"{g}: {fmt_gain(paired(df['recall'], base['bib3']['recall'], gids))}"
                 for g, gids in groups(test).items()]
        lines.append(f"- {kind} (k = {k}): " + "; ".join(cells))
    # against the best selector over 50 chat samples (tools/team_metric.py, test papers)
    per = pd.read_csv(RUN1 / "analysis" / "team_metric_papers.csv.gz", dtype={"paper_id": str})
    sel = per[per.method == "count + reverse, p >= 0.1 (top 1 always) (tuned)"].set_index("paper_id")
    lines += ["", "Against count + authors-to-title over 50 chat samples (p >= 0.1, top 1 always; test):", ""]
    for kind, (k, df) in best.items():
        cells = [f"{g}: {fmt_gain(paired(df['recall'], sel['recall'], gids))}" for g, gids in groups(test).items()]
        lines.append(f"- {kind} (k = {k}) minus the selector: " + "; ".join(cells))
    lines.append(f"- the selector itself: recall {100 * sel.loc[test, 'recall'].mean():.1f}%, true / 100 "
                 f"{100 * sel.loc[test, 'm'].mean():.1f}, invented / 100 {100 * sel.loc[test, 'h'].mean():.1f}")
    out = ROOT / "data" / "outputs" / "s5" / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "agree.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
