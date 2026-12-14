"""Session 5, no new generation: free signals for the first-name choice, and one combined method.

    python tools/analyze_session5_combined.py

Part B continues bib3's author field from one of the three most sampled first names, chosen by
count and the authors-to-title check ("count + rev", fitted on tune). Its ceiling, the best of the
three continuations picked with the answer key, is +3.4 points over bib3, against +0.6 for the
selector. This script asks whether signals that are already computed choose better:
    votes       how many of the five formats' greedy answers name the candidate (as in
                tools/analyze_session5_agree.py; bib3's own answer is one of the five)
    chat count  how many of the 50 chat samples of session 1 name it (merged on surname and first
                initial, as the chat candidates are)
    probe       part C's hidden-state probe score (depth 48, chosen there on tune) of the same name
                among the paper's ten chat candidates. It was read after the chat prompt, not the
                BibTeX one, and is missing for names outside the chat top ten (filled with the tune
                minimum, with an indicator). It reads the model's internals, so it is kept apart
                from the black-box methods.
Each selector is a logistic regression on the tune candidates (label: names a true author), as in
part B. Then one combined method: the continuation chosen by a selector (bib3's own answer when the
chosen candidate's probability is below theta), plus the names that at least k of the five formats
agree on and the answer lacks (no addition, or k = 2-5); theta and k are tuned jointly on the tune
split for mean recall. Reported once on the test split: recall = 1 - HR2 (the team's unit), paired
against bib3, part B and bib3 + agreement (95% bootstrap).
Writes data/outputs/s5/analysis/session5_combined.md.
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache

import numpy as np
import pandas as pd

from s5_common import RUN1, ROOT, context, fmt_gain, greedy_answers, groups, paired, score
from analyze_session5 import first_author_frames
from analyze_session5_agree import FORMATS, names_of
from analyze_session5_probe import pooled_auc, top1

from gts.formats import full_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import name_key, split_answer  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402

RUN5 = ROOT / "data" / "outputs" / "s5"
PROBE = ROOT / "data" / "outputs" / "s5_a100" / "s5_probe_scores"
LAYER = "L48"  # chosen on the tune split in part C
THETAS = [0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.01]
KS = [None, 2, 3, 4, 5]
SELECTORS = {
    "count + rev (part B)": ["log_count", "rev_pmi"],
    "+ votes": ["log_count", "rev_pmi", "votes"],
    "+ votes + chat count": ["log_count", "rev_pmi", "votes", "log_chat"],
    "+ votes + chat count + probe (white-box)": ["log_count", "rev_pmi", "votes", "log_chat", "probe_f", "in_chat10"],
}
key_of = lru_cache(maxsize=None)(name_key)


@lru_cache(maxsize=None)
def keys_in(answer: str) -> frozenset:
    return frozenset(k for k, _ in names_of(answer))


def chat_counts(ids: set[str]) -> tuple[dict[str, Counter], Counter]:
    """paper -> name key -> number of its chat samples naming it (a sample counts a name once);
    and the number of samples per paper."""
    out, n = {}, Counter()
    for r in read_chunks(RUN1 / "samples"):
        pid = r["paper_id"]
        if pid not in ids:
            continue
        cnt = out.setdefault(pid, Counter())
        for text in r["texts"]:
            cnt.update({k for raw in split_answer(text) if (k := key_of(raw))[0]})
        n[pid] += len(r["texts"])
    return out, n


def probe_scores() -> dict[str, dict]:
    """paper -> name key -> part C's probe score at LAYER, for the paper's ten chat candidates."""
    names = {(r["paper_id"], r["rank"]): r["name"] for r in read_items(MC_ITEMS_DIR / "ptrue_candidates.jsonl.gz")}
    out = {}
    for r in read_chunks(PROBE):
        if r["condition"] == "own":
            out.setdefault(r["paper_id"], {})[key_of(names[(r["paper_id"], r["rank"])])] = r["scores"][LAYER]
    return out


def main():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    c = context()
    # the five formats' greedy answers, and how many of them name each person
    answers = {f: greedy_answers(path, f) for f, path in FORMATS.items()}
    ids = [p for p in c["ids"] if all(p in answers[f] for f in FORMATS)]
    idset = set(ids)
    test = [p for p in c["test"] if p in idset]
    tune = [p for p in c["tune"] if p in idset]
    lists = {p: {f: names_of(answers[f][p]) for f in FORMATS} for p in ids}
    votes = {p: Counter(k for f in FORMATS for k, _ in lists[p][f]) for p in ids}
    surface = {}
    for p in ids:
        forms = {}
        for f in FORMATS:
            for k, raw in lists[p][f]:
                forms.setdefault(k, Counter())[raw] += 1
        surface[p] = {k: v.most_common(1)[0][0] for k, v in forms.items()}

    # part B's first-name candidates, with the free signals
    cands, pools = first_author_frames(RUN5)
    cands["split"] = cands.paper_id.map(c["split"])
    cands["log_count"] = np.log(cands["count"])
    cands["key"] = [key_of(n) for n in cands.name]
    chat, n_samples = chat_counts(set(cands.paper_id))
    probe = probe_scores()
    cands["votes"] = [votes[p].get(k, 0) if p in votes else np.nan for p, k in zip(cands.paper_id, cands.key)]
    cands["chat_count"] = [chat.get(p, Counter()).get(k, 0) for p, k in zip(cands.paper_id, cands.key)]
    cands["log_chat"] = np.log1p(cands["chat_count"])
    cands["probe"] = [probe.get(p, {}).get(k, np.nan) for p, k in zip(cands.paper_id, cands.key)]
    cands["in_chat10"] = cands.probe.notna().astype(float)
    cands["probe_f"] = cands.probe.fillna(cands.loc[cands.split == "tune", "probe"].min())
    for name, feats in SELECTORS.items():  # fitted on every tune candidate, as in part B
        ok = cands.dropna(subset=feats)
        fit = ok[ok.split == "tune"]
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(fit[feats], fit.is_true)
        cands[name] = np.nan
        cands.loc[ok.index, name] = model.predict_proba(ok[feats])[:, 1]

    lines = ["# Session 5: free signals for the first-name choice, and one combined method (no new generation)", "",
             f"{len(ids):,} papers with all five formats' greedy answers; {len(tune):,} tune and {len(test):,} test. "
             f"Chat samples per paper: {sorted(Counter(n_samples.values()).items())}.", ""]
    # how often the candidates carry each signal
    t3 = cands[(cands["rank"] < 3) & cands.paper_id.isin(set(test))]
    cover = pd.DataFrame({
        "candidates": t3.groupby("is_true").size(),
        "named by >= 1 format": t3.groupby("is_true").votes.apply(lambda s: (s >= 1).mean()),
        "named by >= 3 formats": t3.groupby("is_true").votes.apply(lambda s: (s >= 3).mean()),
        "in >= 1 chat sample": t3.groupby("is_true").chat_count.apply(lambda s: (s >= 1).mean()),
        "among the chat top ten (has a probe score)": t3.groupby("is_true").in_chat10.mean()})
    cover.index = cover.index.map({False: "false candidates", True: "true candidates"})
    lines += ["The top three first-name candidates of the test papers (part B's pool, 50 first-author samples):", "",
              cover.to_markdown(floatfmt=".3f"), ""]
    # ranking within the top three
    rows = []
    for col, label in [("count", "count"), ("rev_pmi", "authors to title"), ("votes", "format votes"),
                       ("chat_count", "chat count"), ("probe_f", "probe (chat prompt, depth 48)")] + \
                      [(s, f"selector: {s}") for s in SELECTORS]:
        df = t3.dropna(subset=[col])
        rows.append({"score": label, "within-paper AUC": pooled_auc(df, col), "top-1 true": top1(df, col)})
    with_true = t3.groupby("paper_id").is_true.any()
    lines += [f"Ranking the top three (test papers with a true author among them: {int(with_true.sum()):,} of "
              f"{len(with_true):,}, {with_true.mean():.1%}). Top-1 true: among those papers, the share whose "
              "highest-scored candidate is true (ties go to the more sampled name).", "",
              pd.DataFrame(rows).to_markdown(index=False, floatfmt=".3f"), ""]

    # continuations from the top three, and the rules
    cont = {}
    for r in read_chunks(RUN5 / "s5_cont_greedy"):
        _, start, pid = r["record_id"].split("|", 2)
        if start != "true":
            cont[(pid, int(start[1:]))] = full_answer("bib3", r["texts"][0], pools[pid][int(start[1:])]["bibtex"])
    bib3 = answers["bib3"]
    cache = {}

    def scored(pid: str, ans: str) -> tuple:
        if (pid, ans) not in cache:
            cache[(pid, ans)] = score(pid, ans)
        return cache[(pid, ans)]

    def with_agreed(pid: str, ans: str, k) -> str:
        if k is None:
            return ans
        have = keys_in(ans)
        add = [surface[pid][key] for key, v in votes[pid].items() if v >= k and key not in have]
        return "; ".join(([ans] if ans else []) + add)

    def chooser(col: str) -> pd.DataFrame:
        top3 = cands[(cands["rank"] < 3) & cands.paper_id.isin(idset)].dropna(subset=[col])
        return top3.sort_values(["paper_id", col], ascending=[True, False]).drop_duplicates("paper_id").set_index("paper_id")

    def rule(choice: pd.DataFrame | None, col: str | None, theta: float, k, pids: list[str]) -> pd.DataFrame:
        out = {}
        for pid in pids:
            base = bib3[pid]
            if choice is not None and pid in choice.index and choice.at[pid, col] >= theta:
                base = cont.get((pid, int(choice.at[pid, "rank"])), base)
            out[pid] = scored(pid, with_agreed(pid, base, k))
        return pd.DataFrame.from_dict(out, orient="index", columns=["m", "h", "u", "recall"])

    best_tune = {}

    def tuned(col: str | None, ks: list) -> tuple[float, object, pd.DataFrame, list[str]]:
        choice = chooser(col) if col else None
        grid = [(th, k) for th in (THETAS if col else [1.01]) for k in ks]
        tune_recall = {g: rule(choice, col, g[0], g[1], tune)["recall"].mean() for g in grid}
        th, k = max(grid, key=lambda g: tune_recall[g])
        best_tune[(col, tuple(ks))] = tune_recall[(th, k)]
        notes = [f"theta {g[0]:g}, k {g[1]}: {100 * v:.2f}" for g, v in sorted(tune_recall.items(), key=lambda x: -x[1])[:3]]
        return th, k, rule(choice, col, th, k, ids), notes

    methods, notes, tune_best = {}, [], {}
    methods["bib3 greedy (baseline)"] = rule(None, None, 1.01, None, ids)
    _, k, methods["bib3 + agreed names"], nt = tuned(None, KS[1:])
    notes.append(f"- bib3 + agreed names: k = {k} (best on tune: {'; '.join(nt)})")
    for s in SELECTORS:
        th, _, methods[f"first author first, {s}"], nt = tuned(s, [None])
        notes.append(f"- first author first, {s}: theta = {th:g} (best on tune: {'; '.join(nt)})")
    for s in SELECTORS:  # theta and k jointly; k = None (no addition) is one of the choices
        th, k, df, nt = tuned(s, KS)
        methods[f"first author first, {s}, + agreed names (k tuned)"] = df
        tune_best[s] = (100 * best_tune[(s, tuple(KS))], th, k)
        notes.append(f"- first author first, {s}, + agreed names: theta = {th:g}, k = {k} (best on tune: {'; '.join(nt)})")
    black = max((s for s in SELECTORS if "probe" not in s), key=lambda s: tune_best[s][0])
    white = next(s for s in SELECTORS if "probe" in s)
    best_black = methods[f"first author first, {black}, + agreed names (k tuned)"]
    best_white = methods[f"first author first, {white}, + agreed names (k tuned)"]
    notes.append(f"- best black-box rule on tune: {black} (theta {tune_best[black][1]:g}, k {tune_best[black][2]}, "
                 f"tune recall {tune_best[black][0]:.2f}); with the probe: theta {tune_best[white][1]:g}, k "
                 f"{tune_best[white][2]}, tune recall {tune_best[white][0]:.2f}")
    oracle = pd.concat([pd.Series({p: scored(p, cont[(p, r)])[3] for p in ids if (p, r) in cont}) for r in (0, 1, 2)],
                       axis=1).max(axis=1)  # part B's ceiling

    base, partb = methods["bib3 greedy (baseline)"], methods["first author first, count + rev (part B)"]
    agreed = methods["bib3 + agreed names"]
    table = []
    for name, df in methods.items():
        row = {"method": name}
        for g, gids in groups(test).items():
            row[f"{g} (n = {len(gids):,})"] = f"{100 * df.loc[gids, 'recall'].mean():.1f}"
        row["true / 100"] = 100 * df.loc[test, "m"].mean()
        row["invented / 100"] = 100 * df.loc[test, "h"].mean()
        table.append(row)
    row = {"method": "oracle: best of the three continuations, by the answer key (part B's ceiling)"}
    for g, gids in groups(test).items():
        row[f"{g} (n = {len(gids):,})"] = f"{100 * oracle.reindex(gids).mean():.1f}"
    table.append(row)
    lines += ["Test papers, recall = 1 - HR2 (%), by group:", "", pd.DataFrame(table).to_markdown(index=False, floatfmt=".1f"), ""]
    lines += ["Paired gains on the test papers (points, 95% bootstrap):", ""]
    for name, df in methods.items():
        if df is base:
            continue
        cells = [f"{g}: {fmt_gain(paired(df['recall'], base['recall'], gids))}" for g, gids in groups(test).items()]
        lines.append(f"- {name} minus bib3: " + "; ".join(cells))
    lines.append("")
    for name, df in methods.items():
        if df is base or df is partb or df is agreed:
            continue
        lines.append(f"- {name} minus part B: {fmt_gain(paired(df['recall'], partb['recall'], test))}; "
                     f"minus bib3 + agreed names: {fmt_gain(paired(df['recall'], agreed['recall'], test))}")
    lines += ["", "The best black-box rule (chosen on tune) and what the probe adds to it (test papers, by group):", ""]
    for name, (a, b) in {f"best black-box ({black}, + agreed names) minus bib3": (best_black, base),
                         f"best black-box minus part B": (best_black, partb),
                         "with the probe minus the best black-box rule": (best_white, best_black),
                         "first author first: + probe minus + votes + chat count (no addition)":
                             (methods[f"first author first, {white}"], methods["first author first, + votes + chat count"])}.items():
        lines.append(f"- {name}: " + "; ".join(f"{g}: {fmt_gain(paired(a['recall'], b['recall'], gids))}"
                                                for g, gids in groups(test).items()))
    lines += ["", "Note: bib3 + agreed names appends the agreed names to bib3's own answer; tools/analyze_session5_agree.py "
              "rewrites every name in the formats' most frequent spelling, which gives +0.4 instead of +0.3.",
              "", "Choices tuned on the tune split (mean recall, %):", ""] + notes
    out = RUN5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session5_combined.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # the top three candidates with their signals and selector probabilities, and each paper's recall by method
    keep = ["paper_id", "split", "rank", "name", "count", "is_true", "is_first", "rev_pmi", "votes", "chat_count", "probe"]
    cands.loc[cands["rank"] < 3, keep + list(SELECTORS)].to_csv(out / "session5_combined_cands.csv.gz", index=False)
    pd.DataFrame({name: df["recall"] for name, df in methods.items()}).rename_axis("paper_id").to_csv(
        out / "session5_combined_papers.csv.gz")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
