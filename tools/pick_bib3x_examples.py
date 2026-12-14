"""Pick three more sets of three example papers for the BibTeX prompt (session 5, robustness of bib3).

    python tools/pick_bib3x_examples.py

bib3's three examples (gts.formats.FEWSHOT) were picked by hand: tune papers outside the 1,023-paper control
subset, from three fields, with 2-3 authors whose first names are written out (only 8.9% of all papers have
that), with 679-1,650 citations. The new sets follow the same rules, drawn at random (fixed seed): each set
takes three fields at random among those with papers left and one eligible paper from each; the sets share
no paper with each other or with FEWSHOT. Eligible: a tune paper outside the control subset with 257+
citations (513+, the originals' band, leaves 10 papers in two fields), 2-4 authors, every name "First Last"
or "First M. Last" (one-word surnames, as bibtex_name assumes), and no brace or backslash in the title (it
would break the BibTeX entry). Prints the sets as Python literals for gts.formats.FEWSHOT_ALT.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gts.data import load_papers  # noqa: E402
from gts.formats import FEWSHOT  # noqa: E402
from gts.mc import control_subset  # noqa: E402
from gts.splits import load_split  # noqa: E402

SEED = 20261206
MIN_CITATIONS = 257
NAME = re.compile(r"^[A-Z][a-z]+(-[A-Z]?[a-z]+)?( [A-Z]\.)? [A-Z][a-z]+$")
BAD_TITLE = re.compile(r"[{}\\]")


def eligible(row, subset: set[str], taken: set[str]) -> bool:
    return (row.paper_id not in subset and row.paper_id not in taken and row.citations >= MIN_CITATIONS
            and 2 <= len(row.authors) <= 4 and all(NAME.match(a) for a in row.authors)
            and not BAD_TITLE.search(row.title))


def main():
    papers = load_papers()
    split = load_split()
    subset = set(control_subset(papers))
    taken = {e["paper_id"] for e in FEWSHOT}
    pool = papers[[split[p] == "tune" for p in papers.paper_id]]
    pool = pool[[eligible(r, subset, taken) for r in pool.itertuples()]].sort_values("paper_id")
    print(f"# {len(pool)} eligible tune papers; by field: {pool.field.value_counts().to_dict()}")
    rng = np.random.default_rng(SEED)
    sets = []
    for _ in range(3):
        left = pool[~pool.paper_id.isin(taken)]
        fields = rng.choice(sorted(left.field.unique()), size=3, replace=False)
        picked = []
        for f in fields:
            cand = left[left.field == f]
            row = cand.iloc[int(rng.integers(len(cand)))]
            taken.add(row.paper_id)
            picked.append(row)
        sets.append(picked)
    print("FEWSHOT_ALT = {")
    for i, picked in enumerate(sets, 1):
        print(f'    "bib3x{i}": (')
        for r in picked:
            print(f'        {{"paper_id": "{r.paper_id}", "title": {r.title!r}, "year": {int(r.year)},\n'
                  f'         "authors": {list(r.authors)!r}}},  # {r.field}, {int(r.citations)} citations')
        print("    ),")
    print("}")


if __name__ == "__main__":
    main()
