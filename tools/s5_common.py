"""Shared pieces of the session-5 analyses: the papers, labels and splits, scoring in the team's
unit (recall = 1 - HR2), and paired bootstrap gains."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from gts.data import load_papers  # noqa: E402
from gts.formats import FEWSHOT, full_answer  # noqa: E402
from gts.generate import read_chunks  # noqa: E402
from gts.matching import score_answer  # noqa: E402
from gts.splits import load_split  # noqa: E402

RUN1 = ROOT / "data" / "outputs" / "g4_bf16"
ANALYSIS = RUN1 / "analysis"
S4ALL = ROOT / "data" / "outputs" / "s4all"
N_BOOT = 2000
BAND = {b: "cold (0-32)" for b in ["0-2", "3-4", "5-8", "9-16", "17-32"]} | \
       {b: "mid (33-512)" for b in ["33-64", "65-128", "129-256", "257-512"]} | \
       {b: "hot (513+)" for b in ["513-1024", "1025-2048", "2049-4096", "4097+"]}


@lru_cache(maxsize=1)
def context() -> dict:
    papers = load_papers()
    labels = pd.read_csv(ANALYSIS / "session3_labels.csv", dtype={"paper_id": str}).set_index("paper_id")
    split = load_split()
    few = {e["paper_id"] for e in FEWSHOT}
    ids = sorted(set(papers.paper_id) - few)
    return {"papers": papers.set_index("paper_id"), "gt": dict(zip(papers.paper_id, papers.gt_str)),
            "split": split, "ids": ids, "test": [p for p in ids if split[p] == "test"],
            "tune": [p for p in ids if split[p] == "tune"],
            "known": set(labels.index[labels.L1 == "known"]), "hard": set(labels.index[labels.hard_known]),
            "bin": dict(zip(papers.paper_id, papers.citation_bin))}


def hr2(m: int, h: int, u: int) -> float:
    return (h + u) / (m + h + u) if (m + h + u) else 1.0


def score(pid: str, answer: str) -> tuple[int, int, int, float]:
    """(matched, made-up, missed, recall = 1 - HR2) of one answer string for one paper."""
    s = score_answer(context()["gt"][pid], answer)
    m, h, u = s["n_match"], s["n_hal"], s["n_unretr"]
    return m, h, u, 1 - hr2(m, h, u)


def greedy_answers(path: Path, fmt: str, key: str = "paper_id") -> dict[str, str]:
    """paper_id -> the normalized greedy answer of a run directory."""
    return {r[key]: full_answer(fmt, r["texts"][0], r.get("prefix")) for r in read_chunks(path)}


def scored_frame(answers: dict[str, str]) -> pd.DataFrame:
    rows = [(pid, *score(pid, a)) for pid, a in answers.items()]
    return pd.DataFrame(rows, columns=["paper_id", "m", "h", "u", "recall"]).set_index("paper_id")


def paired(a: pd.Series, b: pd.Series, ids: list[str], seed: int = 0, scale: float = 100) -> tuple[float, float, float]:
    """Mean of a - b over ids (times scale) with a 95% paired bootstrap interval."""
    ids = [p for p in ids if p in a.index and p in b.index]
    d = scale * (a.loc[ids].to_numpy(dtype=float) - b.loc[ids].to_numpy(dtype=float))
    rng = np.random.default_rng(seed)
    boot = d[rng.integers(0, len(d), size=(N_BOOT, len(d)))].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi)


def fmt_gain(t: tuple[float, float, float], digits: int = 1) -> str:
    m, lo, hi = t
    return f"{m:+.{digits}f} [{lo:+.{digits}f}, {hi:+.{digits}f}]"


def groups(ids: list[str]) -> dict[str, list[str]]:
    c = context()
    out = {"all": ids, "known (L1)": [p for p in ids if p in c["known"]],
           "hard-known": [p for p in ids if p in c["hard"]]}
    for band in ("cold (0-32)", "mid (33-512)", "hot (513+)"):
        out[band] = [p for p in ids if BAND[c["bin"][p]] == band]
    return out
