"""Unpack session-5 archives from the parallel VMs into data/outputs/s5/.

    python tools/s5_merge.py <archive.tar.gz> [...]

Copies every outputs/s5* directory and run_meta*.json of each archive into data/outputs/s5/
(a directory that already exists locally is kept unless the archive has more chunks), and
appends the archive's progress log to data/outputs/s5/progress_<archive stem>.log.
"""

from __future__ import annotations

import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "outputs" / "s5"


def main(*archives: str):
    DEST.mkdir(parents=True, exist_ok=True)
    for arc in map(Path, archives):
        with tempfile.TemporaryDirectory() as tmp:
            with tarfile.open(arc) as tar:
                tar.extractall(tmp, filter="data")
            out = Path(tmp) / "outputs"
            for d in sorted(out.glob("s5*")):
                if not d.is_dir():
                    continue
                target = DEST / d.name
                n_new = len(list(d.glob("chunk_*.jsonl.gz")))
                n_old = len(list(target.glob("chunk_*.jsonl.gz"))) if target.exists() else -1
                if n_new > n_old:
                    if target.exists():
                        shutil.rmtree(target)
                    shutil.copytree(d, target)
                    print(f"{arc.name}: {d.name} ({n_new} chunks)")
                else:
                    print(f"{arc.name}: {d.name} kept the local copy ({n_old} chunks >= {n_new})")
            for meta in out.glob("run_meta*.json"):
                shutil.copy2(meta, DEST / meta.name)
                print(f"{arc.name}: {meta.name}")
            log = out / "progress.log"
            if log.exists():
                (DEST / f"progress_{arc.name.split('.')[0]}.log").write_text(log.read_text(encoding="utf-8"), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
