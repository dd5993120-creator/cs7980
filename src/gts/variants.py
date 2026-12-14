"""Session 5: title variants, to tell memory of a paper from knowledge of its topic.

    fake   a title for a different, non-existent paper on the same narrow topic. If the model
           names the real paper's authors for it about as often as for the real title, what
           looked like memory of the paper is knowledge of who works on the topic.
    para   the same paper's title in other words. If recall survives, the model keys on the
           paper's content; if it collapses, on the exact title string.

The model under study writes both variants (chat, thinking off, greedy), so no other model's
knowledge enters the prompts. Every variant is checked afterwards: a fake title must not be
another paper of the release, and a share of them is looked up on Semantic Scholar.
"""

from __future__ import annotations

import re

VARIANT_SYSTEM = ("You are an expert academic writer. Return only the requested title, "
                  "with no quotation marks and no other text.")

KINDS = ("fake", "para")


def variant_user_text(kind: str, title: str, year, field: str) -> str:
    head = f"Here is the title of a real {field} paper published in {year}:\n{title}\n\n"
    if kind == "fake":
        return head + ("Write the title of a different paper on the same narrow topic, one that does not exist. "
                       "It should read like a real title from the same field and time, with a similar length, "
                       "but it must not be a rewording of this title: change what the paper does or finds, "
                       "and do not reuse its distinctive phrases. Return the title only.")
    if kind == "para":
        return head + ("Rewrite this title in different words with exactly the same meaning, so that it still "
                       "describes this same paper. Keep technical terms that have no synonym. "
                       "Return the title only.")
    raise ValueError(f"unknown variant kind {kind!r}")


def clean_title(text: str) -> str:
    """The first non-empty line, without a "Title:" label, quotes, asterisks or a final period."""
    lines = [line.strip() for line in text.replace("</think>", "\n").split("\n") if line.strip()]
    if not lines:
        return ""
    t = re.sub(r"^(?:new |hypothetical |rewritten |paraphrased )?title\s*:\s*", "", lines[0], flags=re.I)
    t = t.strip().strip("*").strip().strip("\"'“”‘’").strip()
    return t[:-1] if t.endswith(".") and not t.endswith("..") else t


def normalized(title: str) -> str:
    """Lower case, letters and digits only: for checking that a variant differs from real titles."""
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
