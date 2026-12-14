"""Session 5: are the "fake" titles really papers that do not exist?

    python tools/check_fake_titles.py [run5_dir] [n]      (default data/outputs/s5, 300 titles)

For a random sample of the fake titles of test papers, the Semantic Scholar title-match endpoint
(paper/search/match): the share that matches a real paper, and the share whose match shares an
author with the real paper (a fake title that is in fact another paper by the same team would
inflate recall with fake titles). Unauthenticated requests share one rate limit, so one request
per 1.2 seconds, with retries; responses are cached in data/external/s2_cache_match/.
Writes <run5>/analysis/fake_title_check.md.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from s5_common import ROOT, context

from gts.generate import read_chunks  # noqa: E402
from gts.matching import gt_names, matched_gt_indices  # noqa: E402
from gts.variants import normalized  # noqa: E402

API = "https://api.semanticscholar.org/graph/v1/paper/search/match"
CACHE = ROOT / "data" / "external" / "s2_cache_match"


def match(title: str) -> dict | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / (hashlib.sha256(title.encode()).hexdigest()[:32] + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    url = f"{API}?query={urllib.parse.quote(title)}&fields=title,authors,year"
    for attempt in range(8):
        time.sleep(1.2)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60) as r:
                out = json.loads(r.read())
            path.write_text(json.dumps(out), encoding="utf-8")
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404:  # no match
                out = {"data": []}
                path.write_text(json.dumps(out), encoding="utf-8")
                return out
            time.sleep(min(2 ** attempt, 60))
        except Exception:
            time.sleep(min(2 ** attempt, 60))
    return None


def main(run5: str = "data/outputs/s5", n: str = "300"):
    run5 = Path(run5) if Path(run5).is_absolute() else ROOT / run5
    c = context()
    fake = {r["paper_id"]: r["title"] for r in read_chunks(run5 / "s5_variants_fake") if r["title"]}
    pool = sorted(p for p in c["test"] if p in fake)
    sample = random.Random(0).sample(pool, min(int(n), len(pool)))
    rows = []
    for i, pid in enumerate(sample):
        out = match(fake[pid])
        if out is None:
            continue
        data = out.get("data") or []
        best = data[0] if data else None
        exact = bool(best) and normalized(best.get("title") or "") == normalized(fake[pid])
        shared = False
        if best:
            gts = gt_names(c["gt"][pid])
            shared = any(matched_gt_indices(gts, a.get("name") or "") for a in best.get("authors") or [])
        rows.append({"paper_id": pid, "fake": fake[pid], "match": (best or {}).get("title"), "exact": exact,
                     "shares_author": shared, "matchScore": (best or {}).get("matchScore")})
        if (i + 1) % 50 == 0:
            print(f"{i + 1} checked", flush=True)
    k = len(rows)
    lines = ["# Do the fake titles exist? (Semantic Scholar title match, random test papers)", "",
             f"{k} fake titles checked: an exact title match (normalized) for {sum(r['exact'] for r in rows)} "
             f"({sum(r['exact'] for r in rows) / max(k, 1):.1%}); any returned match shares an author with the real "
             f"paper for {sum(r['shares_author'] for r in rows)} ({sum(r['shares_author'] for r in rows) / max(k, 1):.1%}); "
             f"exact and shared {sum(r['exact'] and r['shares_author'] for r in rows)}.", "",
             "Exact matches:", ""]
    lines += [f"- {r['fake']!r} -> {r['match']!r} (shares an author: {r['shares_author']})" for r in rows if r["exact"]] or ["- none"]
    out_dir = run5 / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "fake_title_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
