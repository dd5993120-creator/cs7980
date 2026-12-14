"""Session 5 on Qwen3-32B: title variants (A) and decomposed generation (B).

    python tools/analyze_session5.py [run5_dir]       (default data/outputs/s5)

A. Is it memory of the paper or of its topic? Recall (1 - HR2, the team's unit) of the bib3 and
   chat greedy answers, and the L1 multiple choice, with the real title, a fake title for a
   non-existent paper on the same topic, and a paraphrase. All test papers, paired by paper.
B. First author first: 50 first-author samples in BibTeX, pooled and scored (count and the
   authors-to-title check), then the author field continued from a chosen first author. The
   choice (which of the top three, and whether to trust it over the plain bib3 answer) is
   tuned on the tune split; recall is reported on the test split, paired against bib3.
Writes <run5>/analysis/session5_qwen.md.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from s5_common import RUN1, ROOT, S4ALL, context, fmt_gain, greedy_answers, groups, paired, scored_frame, score

from gts.decompose import first_author_pool, label_pool  # noqa: E402
from gts.formats import bibtex_name, full_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, matched_gt_indices  # noqa: E402
from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.variants import normalized  # noqa: E402


def mc_won(rows: list[dict], items: dict[str, dict]) -> pd.Series:
    """Orders (0-4) in which each paper's true list is chosen."""
    won = defaultdict(int)
    for r in rows:
        it = items.get(r["item_id"])
        if it is None or not r["letter_logprobs"]:
            continue
        chosen = max(r["letter_logprobs"], key=r["letter_logprobs"].get)
        won[it["paper_id"]] += chosen == it["correct_label"]
    return pd.Series(won, dtype=float)


def part_a(run5: Path, lines: list[str]) -> None:
    c = context()
    test = c["test"]
    titles = c["papers"]["title"]
    lines += ["## A. Memory of the paper or of its topic?", ""]
    real_norm = {normalized(t) for t in titles}
    for kind in ("fake", "para"):
        rows = read_chunks(run5 / f"s5_variants_{kind}")
        empty = sum(not r["title"] for r in rows)
        same = sum(normalized(r["title"]) == normalized(titles[r["paper_id"]]) for r in rows if r["title"])
        other = sum(normalized(r["title"]) in real_norm and normalized(r["title"]) != normalized(titles[r["paper_id"]])
                    for r in rows if r["title"])
        ratio = np.median([len(r["title"].split()) / max(len(titles[r["paper_id"]].split()), 1) for r in rows if r["title"]])
        lines.append(f"- {kind}: {len(rows):,} titles; empty {empty}; identical to the real title {same}; "
                     f"equal to another release title {other}; median length ratio {ratio:.2f}")
        for r in rows[:3]:
            lines.append(f"  - {titles[r['paper_id']][:90]!r} -> {r['title'][:90]!r}")
    lines.append("")
    base = {"bib3": scored_frame(greedy_answers(S4ALL / "gen4all_bib3_greedy", "bib3")),
            "chat0": scored_frame(greedy_answers(RUN1 / "greedy", "chat0"))}
    table = []
    for fmt in ("bib3", "chat0"):
        for kind in ("fake", "para"):
            if not (run5 / f"s5_{kind}_{fmt}_greedy").exists():  # the answers come after the variants
                continue
            ans = {r["paper_id"]: full_answer(fmt, r["texts"][0]) for r in read_chunks(run5 / f"s5_{kind}_{fmt}_greedy")}
            df = scored_frame(ans)
            for g, gids in groups(test).items():
                gids = [p for p in gids if p in df.index]
                table.append({"format": fmt, "title": kind, "papers": g, "n": len(gids),
                              "recall, real title %": 100 * base[fmt].loc[gids, "recall"].mean(),
                              "recall, variant %": 100 * df.loc[gids, "recall"].mean(),
                              "variant - real": fmt_gain(paired(df["recall"], base[fmt]["recall"], gids)),
                              "true/100 real": 100 * base[fmt].loc[gids, "m"].mean(),
                              "true/100 variant": 100 * df.loc[gids, "m"].mean()})
    if table:
        lines += ["Recall with each title (test papers; gains paired by paper, 95% bootstrap):", "",
                  pd.DataFrame(table).to_markdown(index=False, floatfmt=".1f"), ""]
    # multiple choice
    if not any((run5 / f"s5_mc_{kind}").exists() for kind in ("fake", "para")):
        return
    items = {it["item_id"]: it for it in read_items(MC_ITEMS_DIR / "real_team.jsonl.gz")}
    real = mc_won([r for r in read_chunks(RUN1 / "mc_real_team") if "|standard|" in r["item_id"]], items)
    mc = {"real": real}
    for kind in ("fake", "para"):
        if (run5 / f"s5_mc_{kind}").exists():
            vitems = {k.replace("|standard|", f"|title_{kind}|"): v for k, v in items.items() if "|standard|" in k}
            mc[kind] = mc_won(read_chunks(run5 / f"s5_mc_{kind}"), vitems)
    swapped = mc_won([r for r in read_chunks(RUN1 / "mc_real_team") if "|title_swapped|" in r["item_id"]], items)
    rows = []
    for g, gids in groups(test).items():
        row = {"papers": g, "n": len(gids)}
        for k, s in mc.items():
            row[f"known, {k} title"] = (s.reindex(gids) >= 3).mean()
        if "fake" in mc:
            row["known with real, not with fake"] = ((mc["real"].reindex(gids) >= 3) & (mc["fake"].reindex(gids) < 3)).mean()
        rows.append(row)
    lines += ["L1 multiple choice, share of papers whose true list is chosen in at least 3 of 4 orders (test):", "",
              pd.DataFrame(rows).to_markdown(index=False, floatfmt=".3f"), "",
              f"For reference, another paper's title (session 1 control, 1,023-paper subset, all splits): "
              f"{(swapped >= 3).mean():.3f}.", ""]


def first_author_frames(run5: Path) -> tuple[pd.DataFrame, dict]:
    """One row per (paper, first-author candidate) with count, rev_pmi and labels; the pools."""
    c = context()
    lp = {r["record_id"]: r["logprob"] for r in read_chunks(run5 / "s5_first_score")}
    rows, pools = [], {}
    for r in read_chunks(run5 / "s5_first_samples"):
        pid = r["paper_id"]
        pool = label_pool(first_author_pool(r["texts"]), c["gt"][pid])
        pools[pid] = pool
        none = lp.get(f"title|none|{pid}")
        for cand in pool:
            rows.append({"paper_id": pid, "rank": cand["rank"], "count": cand["count"], "is_true": cand["is_true"],
                         "is_first": cand["is_first"], "name": cand["name"], "bibtex": cand["bibtex"],
                         "rev_pmi": lp.get(f"title|author|{pid}|{cand['rank']}", np.nan) - (none if none is not None else np.nan)})
    return pd.DataFrame(rows), pools


def part_b(run5: Path, lines: list[str]) -> None:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    c = context()
    test, tune = c["test"], c["tune"]
    lines += ["## B. First author first (decomposed generation in BibTeX)", ""]
    cands, pools = first_author_frames(run5)
    cands["log_count"] = np.log(cands["count"])
    cands["split"] = cands.paper_id.map(c["split"])
    bib3 = scored_frame(greedy_answers(S4ALL / "gen4all_bib3_greedy", "bib3"))
    bib3_first_true = {}
    for r in read_chunks(S4ALL / "gen4all_bib3_greedy"):
        names = full_answer("bib3", r["texts"][0]).split("; ")
        bib3_first_true[r["paper_id"]] = bool(names and names[0] and score(r["paper_id"], names[0])[0])
    top = cands[cands["rank"] == 0].set_index("paper_id")
    t = [p for p in test if p in top.index]
    lines.append(f"- Pools: {len(pools):,} papers; mean {cands.groupby('paper_id').size().mean():.1f} distinct first names in 50 samples.")
    lines.append(f"- Test: the most sampled first name is a true author for {top.loc[t, 'is_true'].mean():.1%} of papers "
                 f"(the true first author for {top.loc[t, 'is_first'].mean():.1%}); bib3's greedy first name is a true "
                 f"author for {np.mean([bib3_first_true[p] for p in t]):.1%}; a true author is among the top 3 for "
                 f"{cands[cands.paper_id.isin(t) & (cands['rank'] < 3)].groupby('paper_id').is_true.any().reindex(t, fill_value=False).mean():.1%}.")
    feats = ["log_count", "rev_pmi"]
    ok = cands.dropna(subset=feats)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(
        ok[ok.split == "tune"][feats], ok[ok.split == "tune"].is_true)
    cands["p"] = np.nan
    cands.loc[ok.index, "p"] = model.predict_proba(ok[feats])[:, 1]
    # continuations
    cont = {}
    for r in read_chunks(run5 / "s5_cont_greedy"):
        _, start, pid = r["record_id"].split("|", 2)
        if start == "true":
            gts = gt_names(c["gt"][pid])
            prefix = bibtex_name(gts[0]) if gts else ""
        else:
            prefix = pools[pid][int(start[1:])]["bibtex"]
        cont[(pid, start)] = full_answer("bib3", r["texts"][0], prefix)
    scored = {k: score(k[0], a) for k, a in cont.items()}
    frame = {}
    for start in ("c0", "c1", "c2", "true"):
        rows = {pid: scored[(pid, s)] for (pid, s) in scored if s == start}
        frame[start] = pd.DataFrame.from_dict(rows, orient="index", columns=["m", "h", "u", "recall"])
    # choose among the top three by p; trust the choice over bib3 when p >= theta (tuned)
    top3 = cands[cands["rank"] < 3].sort_values(["paper_id", "p"], ascending=[True, False]).drop_duplicates("paper_id")
    choice = top3.set_index("paper_id")[["rank", "p"]]

    def method(theta: float) -> pd.DataFrame:
        out = {}
        for pid in bib3.index:
            if pid in choice.index and choice.at[pid, "p"] >= theta and (pid, f"c{int(choice.at[pid, 'rank'])}") in scored:
                out[pid] = scored[(pid, f"c{int(choice.at[pid, 'rank'])}")]
            else:
                out[pid] = tuple(bib3.loc[pid, ["m", "h", "u", "recall"]])
        return pd.DataFrame.from_dict(out, orient="index", columns=["m", "h", "u", "recall"])

    thetas = [0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.01]
    tuned = {th: method(th) for th in thetas}
    best = max(thetas, key=lambda th: tuned[th].loc[[p for p in tune if p in tuned[th].index], "recall"].mean())
    oracle3 = pd.concat([frame[s]["recall"] for s in ("c0", "c1", "c2")], axis=1).max(axis=1)
    methods = {"bib3 greedy (baseline)": bib3,
               "continue from the most sampled first name": frame["c0"],
               f"continue from the best of the top 3 by p, when p >= {best:g} (tuned)": tuned[best],
               "continue from the best of the top 3 by p, always": tuned[0.0],
               "cue: continue from the true first author (measurement)": frame["true"]}
    table = []
    for name, df in methods.items():
        for g, gids in groups(test).items():
            gids = [p for p in gids if p in df.index]
            row = {"method": name, "papers": g, "n": len(gids), "recall %": 100 * df.loc[gids, "recall"].mean(),
                   "true / 100": 100 * df.loc[gids, "m"].mean(), "invented / 100": 100 * df.loc[gids, "h"].mean()}
            if name != "bib3 greedy (baseline)":
                row["gain over bib3"] = fmt_gain(paired(df["recall"], bib3["recall"], gids))
            table.append(row)
    for g, gids in groups(test).items():
        gids = [p for p in gids if p in oracle3.index]
        table.append({"method": "oracle: best of the three continuations", "papers": g, "n": len(gids),
                      "recall %": 100 * oracle3.loc[gids].mean(),
                      "gain over bib3": fmt_gain(paired(oracle3, bib3["recall"], gids))})
    tdf = pd.DataFrame(table)
    lines += [f"Tuned threshold: {best:g} (tune recall by threshold: "
              + ", ".join(f"{th:g}: {100 * tuned[th].loc[[p for p in tune if p in tuned[th].index], 'recall'].mean():.2f}" for th in thetas)
              + ")", "",
              "Test papers, recall = 1 - HR2 (%):", "", tdf.to_markdown(index=False, floatfmt=".1f"), ""]
    # one right name brings back the team (a measurement: it starts from the answer key's first author)
    bib3_text = greedy_answers(S4ALL / "gen4all_bib3_greedy", "bib3")
    lines += ["The other true authors (all but the first) of test papers with two or more authors: the share named by "
              "the continuation from the true first author, and by bib3's greedy answer; mean over papers, as session "
              "4's cue (pooled over authors in brackets):", ""]
    for g, gids in groups(test).items():
        cue_share, bib_share, n_oth, got_cue, got_bib = [], [], 0, 0, 0
        for pid in gids:
            gl = gt_names(c["gt"][pid])
            if len(gl) < 2 or (pid, "true") not in cont:
                continue
            others = set(range(1, len(gl)))
            k_cue = len(matched_gt_indices(gl, cont[(pid, "true")]) & others)
            k_bib = len(matched_gt_indices(gl, bib3_text[pid]) & others)
            cue_share.append(k_cue / len(others))
            bib_share.append(k_bib / len(others))
            n_oth, got_cue, got_bib = n_oth + len(others), got_cue + k_cue, got_bib + k_bib
        lines.append(f"- {g}: {len(cue_share):,} papers; after the true first author {np.mean(cue_share):.1%}, in bib3's "
                     f"answer {np.mean(bib_share):.1%} ({n_oth:,} other authors: {got_cue / n_oth:.1%} and {got_bib / n_oth:.1%})")
    lines.append("")
    # within-paper ranking of the first-author candidates
    from analyze_session5_probe import pooled_auc, top1
    tt = cands[cands.split == "test"].dropna(subset=["p"])
    lines += [f"First-author candidates, test: within-paper AUC count {pooled_auc(tt, 'count'):.3f}, "
              f"rev_pmi {pooled_auc(tt, 'rev_pmi'):.3f}, count + rev_pmi {pooled_auc(tt, 'p'):.3f}; top-1 true "
              f"{top1(tt, 'count'):.3f} / {top1(tt, 'rev_pmi'):.3f} / {top1(tt, 'p'):.3f}", ""]


def main(run5: str = "data/outputs/s5"):
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    lines = ["# Session 5 on Qwen3-32B: title variants and decomposed generation", ""]
    if (run5 / "s5_variants_fake").exists():
        part_a(run5, lines)
    if (run5 / "s5_cont_greedy").exists():
        part_b(run5, lines)
    out = run5 / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "session5_qwen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
