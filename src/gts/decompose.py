"""Session 5: decomposed generation in the BibTeX format.

Session 4 found that one true name brings back much of a team: started with the true first
author, the model names twice as many co-authors. Starting with the selector's top chat
candidate did not help, because that candidate was usually wrong. So:

    1. sample the first author alone (format bib3f: bib3's prompt, stopped before " and ")
    2. pool the sampled first names (merged on surname and first initial, ranked by count),
       and score each with the authors-to-title check of session 3
    3. continue the BibTeX author field greedily from each of the top candidates (and, as a
       measurement only, from the true first author)
    4. choose, on the tune split, when to trust a continuation over the plain bib3 answer
"""

from __future__ import annotations

from collections import Counter

from gts.formats import bibtex_field, parse_bibtex_authors
from gts.matching import display_name, gt_names, matched_gt_indices, name_key
from gts.selection import apa_author

N_FIRST = 10       # first-author candidates kept per paper (scored)
N_CONTINUE = 3     # candidates continued per paper


def first_name_bibtex(text: str) -> str:
    """The first name of a sampled field, as the model wrote it in BibTeX ("Chua, Tat-Seng")."""
    return bibtex_field(text).split(" and ")[0].strip().rstrip(",").strip()


def first_author_pool(texts: list[str], n: int = N_FIRST) -> list[dict]:
    """Distinct first names across the samples, ranked by how many samples name them (ties:
    first seen), each with its most frequent BibTeX form, which becomes the continuation prefix."""
    counts, first_seen, bib_forms, names = Counter(), {}, {}, {}
    for i, text in enumerate(texts):
        raw = first_name_bibtex(text)
        parsed = parse_bibtex_authors(raw)
        if not parsed:
            continue
        key = name_key(parsed[0])
        if not key[0]:
            continue
        counts[key] += 1
        first_seen.setdefault(key, i)
        bib_forms.setdefault(key, Counter())[raw] += 1
        names.setdefault(key, Counter())[parsed[0]] += 1
    ranked = sorted(counts, key=lambda k: (-counts[k], first_seen[k]))[:n]
    return [{"rank": r, "name": names[k].most_common(1)[0][0], "bibtex": bib_forms[k].most_common(1)[0][0],
             "count": counts[k]} for r, k in enumerate(ranked)]


def label_pool(pool: list[dict], gt_str: str) -> list[dict]:
    """is_true: names any true author; is_first: names the true first author."""
    gts = gt_names(gt_str)
    out = []
    for c in pool:
        hit = matched_gt_indices(gts, c["name"])
        out.append(c | {"is_true": bool(hit), "is_first": 0 in hit})
    return out


def score_records(paper: dict, pool: list[dict]) -> list[dict]:
    """Authors-to-title records (gts.prompts.score_texts, kind "title") for one paper's pool:
    the title after "Lastname, F. et al. (year).", and once after "Anonymous (year)."."""
    pid, base = paper["paper_id"], {"paper_id": paper["paper_id"], "year": int(paper["year"])}
    rows = [base | {"record_id": f"title|author|{pid}|{c['rank']}", "kind": "title", "rank": c["rank"],
                    "title": paper["title"], "author": apa_author(display_name(c["name"]))} for c in pool]
    if pool:
        rows.append(base | {"record_id": f"title|none|{pid}", "kind": "title", "rank": None,
                            "title": paper["title"], "author": None})
    return rows


def continuation_records(paper: dict, pool: list[dict], n: int = N_CONTINUE, cue: str | None = None) -> list[dict]:
    """bib3 records whose author field starts with a candidate (prefix in BibTeX form); with
    `cue`, one more record started with that name (the true first author, a measurement)."""
    base = {"paper_id": paper["paper_id"], "fmt": "bib3", "title": paper["title"], "year": int(paper["year"])}
    rows = [base | {"record_id": f"cont|c{c['rank']}|{paper['paper_id']}", "start": f"c{c['rank']}",
                    "prefix": c["bibtex"]} for c in pool[:n]]
    if cue:
        rows.append(base | {"record_id": f"cont|true|{paper['paper_id']}", "start": "true", "prefix": cue})
    return rows
