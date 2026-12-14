"""Session 5 inputs built locally: the candidates whose hidden states the probe reads.

    python tools/build_session5_items.py

Writes data/mc_items/s5_probe_cands.jsonl.gz: for every paper, the top-10 candidates of its 50
ordinary samples (session 3's score_cands: the name as the model wrote it most often), each to be
read as the first name of the answer to the paper's prompt ("own"), and on the 1,023-paper control
subset once more with the title of the paper's swap partner ("swap", session 1's title-swapped
control): if a probe separates true from false candidates there too, it reads name priors, not
memory of the paper.
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gts.mc import read_items  # noqa: E402
from gts.paths import MC_ITEMS_DIR  # noqa: E402
from gts.splits import load_split  # noqa: E402


def main():
    split = load_split()
    cands = [r for r in read_items(MC_ITEMS_DIR / "score_cands.jsonl.gz")
             if r["kind"] == "author" and r["record_id"].startswith("author|title|")]
    swapped = {it["paper_id"]: it["title"] for it in read_items(MC_ITEMS_DIR / "real_team.jsonl.gz")
               if it["condition"] == "title_swapped"}
    rows = []
    for c in sorted(cands, key=lambda r: (r["paper_id"], r["rank"])):
        base = {"paper_id": c["paper_id"], "rank": c["rank"], "year": c["year"], "name": c["name"],
                "count": c["count"], "is_true": c["is_true"], "split": split[c["paper_id"]]}
        rows.append(base | {"record_id": f"probe|own|{c['paper_id']}|{c['rank']}", "condition": "own",
                            "title": c["title"]})
        if c["paper_id"] in swapped:
            rows.append(base | {"record_id": f"probe|swap|{c['paper_id']}|{c['rank']}", "condition": "swap",
                                "title": swapped[c["paper_id"]]})
    path = MC_ITEMS_DIR / "s5_probe_cands.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    own = [r for r in rows if r["condition"] == "own"]
    print(f"{path.name}: {len(rows)} records ({len(own)} own, {len(rows) - len(own)} swap); "
          f"{len({r['paper_id'] for r in own})} papers; true share {sum(r['is_true'] for r in own) / len(own):.3f}")


if __name__ == "__main__":
    main()
