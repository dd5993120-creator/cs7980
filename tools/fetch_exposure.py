"""How often each paper appears in a large open pretraining corpus, from the public infini-gram API.

    python tools/fetch_exposure.py [index] [workers]

For every paper of the release: the number of occurrences of its exact title (as written, and in
sentence case when that differs), and of its first author's name as the release writes it. The
default index is OLMo-mix-1124 (4.6T Llama-2 tokens: DCLM web text, peS2o papers, arXiv,
Wikipedia, ...), the pretraining mix of OLMo 2. No public index covers the data of a newer model,
so this is a proxy for how present a paper is in typical pretraining text, used for every model.

Counts are exact n-gram matches at token boundaries, so they are lower bounds (a title after a
quote mark or with other capitalisation is missed). Conjunctions (title AND surname) are not used:
the API subsamples frequent clauses such as common surnames, which turns most of them into 0.
Results are appended to data/external/exposure_<index>.jsonl, so an interrupted run resumes.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gts.data import load_papers  # noqa: E402

API = "https://api.infini-gram.io/"


PAUSE = 0.3  # seconds between one worker's requests; four workers without a pause got HTTP 403 after ~700


def count(index: str, query: str, tries: int = 8) -> int | None:
    payload = json.dumps({"index": index, "query_type": "count", "query": query}).encode()
    for attempt in range(tries):
        try:
            time.sleep(PAUSE)
            req = urllib.request.Request(API, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.loads(r.read())
            if out.get("error"):
                raise RuntimeError(out["error"])
            return int(out["count"])
        except urllib.error.HTTPError as e:  # 403/429: the API is throttling us; wait it out
            wait = 60 * (attempt + 1) if e.code in (403, 429) else 2 ** attempt
            if attempt == tries - 1:
                print(f"giving up on {query[:60]!r}: {e}", flush=True)
                return None
            time.sleep(wait)
        except Exception as e:  # network errors: back off and retry
            if attempt == tries - 1:
                print(f"giving up on {query[:60]!r}: {e}", flush=True)
                return None
            time.sleep(2 ** attempt)
    return None


def sentence_case(title: str) -> str:
    return title[:1] + title[1:].lower()


def paper_counts(index: str, p: dict) -> dict:
    title = " ".join(str(p["title"]).split())
    row = {"paper_id": p["paper_id"], "title_count": count(index, title)}
    sc = sentence_case(title)
    row["title_sc_count"] = count(index, sc) if sc != title else 0
    first = p["authors"][0] if len(p["authors"]) else ""
    row["first_author"] = first
    row["first_author_count"] = count(index, first) if first else None
    return row


def main(index: str = "v4_olmo-mix-1124_llama", workers: str = "4"):
    out = ROOT / "data" / "external" / f"exposure_{index}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(line)["paper_id"] for line in out.read_text(encoding="utf-8").splitlines() if line.strip()}
    papers = [p for p in load_papers().sort_values("paper_id").to_dict("records") if p["paper_id"] not in done]
    print(f"{len(done)} done, {len(papers)} to go, index {index}", flush=True)
    lock, t0, n = threading.Lock(), time.time(), 0
    with ThreadPoolExecutor(int(workers)) as pool, out.open("a", encoding="utf-8") as f:
        futures = [pool.submit(paper_counts, index, p) for p in papers]
        for fut in as_completed(futures):
            row = fut.result()
            if row["title_count"] is None:
                continue  # retried later on resume
            with lock:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                n += 1
                if n % 500 == 0:
                    print(f"{n} papers in {time.time() - t0:.0f}s", flush=True)
    print(f"done: {n} papers in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
