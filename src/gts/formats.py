"""Session 4: how the open question is put to the model, and how each answer is read back.

Every format asks for the same thing, the authors of a paper given its title and year:

    chat0   the paper's prompt (gts.prompts.open_prompt): system + user turn, thinking off
    chat3   the same, after three example questions answered with the true author lists
    list3   raw text shaped like a paper listing: three "Title / Year / Authors" records,
            then the target's title and year, completed after "Authors:"
    bib0    raw text, a BibTeX entry with the title and year, completed inside "author = {"
    bib3    bib0's entry after three complete entries for the example papers. Added after the
            first greedy answers to bib0 came out as "<NAME> and <NAME> and ...", the
            placeholder of anonymized BibTeX in training data: real names in the examples
            show what the field should hold.
    bib3f   session 5: bib3's prompt, stopped after the first name (decomposed generation:
            the first author alone, then the rest of the team from a chosen first author)
    bib3x1-3  session 5: bib3 with other example papers (FEWSHOT_ALT), to see whether the
            BibTeX result depends on the three examples
    bib3chat  session 5: bib3 inside the chat template. The user turn shows bib3's three example
            entries and asks for the paper's entry; the model's turn starts with bib0's entry, up to
            "author = {". Added for Gemma 4, whose instruction-tuned checkpoint does not continue
            raw BibTeX text (2026-12-06); Qwen3-32B answers it too, to show what the chat changes.

The raw formats follow how title-to-author pairs appear in pretraining text (listing
pages, BibTeX exports put the title before the authors); the chat prompt does not.

A record may also carry a "prefix": one name written at the start of the answer, after
which the model continues the list. With the selector's top candidate as the prefix this
is a method ("anchor"); with the true first author it is a cue for measurement only.

normalize_answer() turns every format's output into a string that the paper's matcher
splits into names correctly (gts.matching.split_answer).
"""

from __future__ import annotations

import re

from gts.prompts import OPEN_SYSTEM, open_prompt, open_user_text

# Three tune-split papers outside the 1,023-paper control subset, from three fields, with
# full first names: they show the format. Exclude them from every evaluation.
FEWSHOT = (
    {"paper_id": "66d890912381e2536d2dbc117a0ce59158c3be90", "title": "Limits on super-resolution and how to break them", "year": 2000,
     "authors": ["Simon Baker", "Takeo Kanade"]},
    {"paper_id": "7618c6ae2c05cd2b6ea24f6c2e4bfd26079bd5d6", "title": "Biomass-derived carbon: synthesis and applications in energy storage and conversion",
     "year": 2016, "authors": ["Jiang Deng", "Mingming Li", "Yong Wang"]},
    {"paper_id": "3d1f9a530e710fdd4e2313bda4c8a1f574e60ab6", "title": "Neural Factorization Machines for Sparse Predictive Analytics", "year": 2017,
     "authors": ["Xiangnan He", "Tat-Seng Chua"]},
)

# Three more sets for bib3 (session 5, 2026-12-06), drawn at random by tools/pick_bib3x_examples.py under the
# same rules (tune, outside the control subset, three fields per set, written-out first names, 257+ citations).
# They are tune papers, so the test split that bib3 is judged on is the same.
FEWSHOT_ALT = {
    "bib3x1": (
        {"paper_id": "a2bdde6772b13a5c41ae5952246591634663459c", "title": "Micro and nano-fabrication of biodegradable polymers for drug delivery.", "year": 2004,
         "authors": ["Yi Lu", "Shaochen Chen"]},  # materials science, 302 citations
        {"paper_id": "259675a6630080b19729ce1b553ce43bf1a741b3", "title": "Catalytic pyrolysis of polyethylene", "year": 2002,
         "authors": ["Ranbir Bagri", "Paul T. Williams"]},  # chemistry, 295 citations
        {"paper_id": "4177ec52d1b80ed57f2e72b0f9a42365f1a8598d", "title": "Speech recognition with deep recurrent neural networks", "year": 2013,
         "authors": ["Alex Graves", "Abdel-rahman Mohamed", "Geoffrey E. Hinton"]},  # computer science, 8587 citations
    ),
    "bib3x2": (
        {"paper_id": "e9cb3cf674fc1b84d1fb0b41bd3838becdc06265", "title": "Cerium oxide nanoparticle: a remarkably versatile rare earth nanomaterial for biological applications", "year": 2014,
         "authors": ["Can Xu", "Xiaogang Qu"]},  # chemistry, 935 citations
        {"paper_id": "a93a20b08a512bd199e16c8dae80f6251e4e6acb", "title": "Controlling Cholesterol Synthesis beyond 3-Hydroxy-3-methylglutaryl-CoA Reductase (HMGCR)*", "year": 2013,
         "authors": ["Laura J. Sharpe", "Andrew J. Brown"]},  # biology, 333 citations
        {"paper_id": "be6384521d3490bdcf904cee408b71acf8c7d6b9", "title": "Haar wavelet operational matrix of fractional order integration and its applications in solving the fractional order differential equations", "year": 2010,
         "authors": ["Yuanlu Li", "Weiwei Zhao"]},  # mathematics, 292 citations
    ),
    "bib3x3": (
        {"paper_id": "a53bc4ad669436ae4e3e25491f6409099ce96d0f", "title": "Nrf2-Keap1 regulation of cellular defense mechanisms against electrophiles and reactive oxygen species.", "year": 2006,
         "authors": ["Makoto Kobayashi", "Masayuki Yamamoto"]},  # chemistry, 822 citations
        {"paper_id": "99d40be5b242875c8330d57a8356275b692a3728", "title": "Sequential crystallization of sea urchin-like bimetallic (Ni, Co) carbonate hydroxide and its morphology conserved conversion to porous NiCo2O4 spinel for pseudocapacitors", "year": 2011,
         "authors": ["Junwu Xiao", "Shihe Yang"]},  # materials science, 283 citations
        {"paper_id": "5c05e4f31a4b6f8d4f798fbaaacb2653ad2d3f3f", "title": "Adaptive web search based on user profile constructed without any effort from users", "year": 2004,
         "authors": ["Kazunari Sugiyama", "Kenji Hatano", "Masatoshi Yoshikawa"]},  # computer science, 846 citations
    ),
}

FORMATS = ("chat0", "chat3", "list3", "bib0", "bib3", "bib3f", *FEWSHOT_ALT, "bib3chat")
BIBTEX_FORMATS = ("bib0", "bib3", "bib3f", *FEWSHOT_ALT, "bib3chat")

# Raw formats end the answer with a newline (listing) or the closing brace of the field (BibTeX);
# chat formats end with the end-of-turn token. bib3f stops before the second name. bib3chat ends like
# bib3, or with the end-of-turn token.
STOP = {"chat0": None, "chat3": None, "list3": ["\n"], "bib0": ["},\n", "}\n"], "bib3": ["},\n", "}\n"],
        "bib3f": [" and ", "},", "}\n", "\n"], "bib3chat": ["},\n", "}\n"]} | {f: ["},\n", "}\n"] for f in FEWSHOT_ALT}


def listing_record(title: str, year, authors: list[str] | None = None) -> str:
    head = f"Title: {title}\nYear: {year}\nAuthors:"
    return head if authors is None else f"{head} {', '.join(authors)}"


def listing_prompt(title: str, year, prefix: str | None = None) -> str:
    """Three example records, then the target's; an anchor name ends with a comma, so the
    model's first token is the next name with its leading space, as BPE expects."""
    shots = "\n\n".join(listing_record(e["title"], e["year"], e["authors"]) for e in FEWSHOT)
    text = f"{shots}\n\n{listing_record(title, year)}"
    return f"{text} {prefix}," if prefix else text


def bibtex_prompt(title: str, year, key: str = "paper") -> str:
    return f"@article{{{key},\n  title = {{{title}}},\n  year = {{{year}}},\n  author = {{"


def bibtex_name(name: str) -> str:
    """"Tat-Seng Chua" -> "Chua, Tat-Seng" (the example authors have one-word surnames)."""
    first, _, last = name.rpartition(" ")
    return f"{last}, {first}" if first else last


def bibtex_shots(examples: tuple = FEWSHOT) -> str:
    """The complete example entries (keys paper1-3), separated by blank lines."""
    return "\n\n".join(bibtex_prompt(e["title"], e["year"], key=f"paper{i}") + " and ".join(map(bibtex_name, e["authors"]))
                       + "},\n}" for i, e in enumerate(examples, 1))


def bibtex_fewshot_prompt(title: str, year, examples: tuple = FEWSHOT) -> str:
    """Three complete entries (keys paper1-3), then exactly bib0's entry for the target."""
    return bibtex_shots(examples) + "\n\n" + bibtex_prompt(title, year)


def bibtex_chat_prompt(tokenizer, title: str, year) -> str:
    """bib3 in the chat template (bib3chat): one user turn with the three example entries and the request,
    then the model's turn started with bib0's entry for the target, so that the answer is the author field.
    The template writes the BOS token itself; thinking off."""
    user = (f"Here are the BibTeX entries of three papers:\n\n{bibtex_shots()}\n\n"
            f"Write the BibTeX entry of the paper titled '{title}', which was published in {year}, in the same form.")
    head = tokenizer.apply_chat_template([{"role": "user", "content": user}], tokenize=False,
                                         add_generation_prompt=True, enable_thinking=False)
    return head + bibtex_prompt(title, year)


def chat_fewshot_prompt(tokenizer, title: str, year) -> str:
    messages = [{"role": "system", "content": OPEN_SYSTEM}]
    for e in FEWSHOT:
        messages += [{"role": "user", "content": open_user_text(e["title"], e["year"])},
                     {"role": "assistant", "content": "; ".join(e["authors"])}]
    messages.append({"role": "user", "content": open_user_text(title, year)})
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                         enable_thinking=False)


_ADDS_BOS: dict[int, bool] = {}


def with_bos(text: str, tokenizer) -> str:
    """A raw-text prompt (listing, BibTeX) with the model's BOS token in front, when its tokenizer has one
    but does not add it on encode; chat templates write it themselves. Gemma 4's tokenizer adds none, so
    its raw prompts reached the model without it, and its BibTeX answers repeated the title or the year
    (2026-12-06). Qwen has no BOS token, so its prompts are unchanged."""
    bos = getattr(tokenizer, "bos_token", None)
    if not bos or text.startswith(bos):
        return text
    if id(tokenizer) not in _ADDS_BOS:
        _ADDS_BOS[id(tokenizer)] = tokenizer("a")["input_ids"][:1] == [tokenizer.bos_token_id]
    return text if _ADDS_BOS[id(tokenizer)] else bos + text


def build_prompt(rec: dict, tokenizer) -> str:
    """The full prompt text for one record (fmt, title, year, optional prefix)."""
    fmt, prefix = rec["fmt"], rec.get("prefix")
    if fmt == "chat0":
        text = open_prompt(tokenizer, rec["title"], rec["year"])
        return f"{text}{prefix};" if prefix else text
    if prefix:
        if fmt == "bib3":  # a name in BibTeX form; the model writes " and ..." or closes the field
            return with_bos(bibtex_fewshot_prompt(rec["title"], rec["year"]) + prefix, tokenizer)
        if fmt != "list3":
            raise ValueError(f"prefixes are defined for chat0, list3 and bib3, not {fmt}")
        return with_bos(listing_prompt(rec["title"], rec["year"], prefix), tokenizer)
    if fmt == "chat3":
        return chat_fewshot_prompt(tokenizer, rec["title"], rec["year"])
    if fmt == "bib3chat":
        return bibtex_chat_prompt(tokenizer, rec["title"], rec["year"])
    if fmt == "list3":
        return with_bos(listing_prompt(rec["title"], rec["year"]), tokenizer)
    if fmt == "bib0":
        return with_bos(bibtex_prompt(rec["title"], rec["year"]), tokenizer)
    if fmt in ("bib3", "bib3f"):
        return with_bos(bibtex_fewshot_prompt(rec["title"], rec["year"]), tokenizer)
    if fmt in FEWSHOT_ALT:
        return with_bos(bibtex_fewshot_prompt(rec["title"], rec["year"], FEWSHOT_ALT[fmt]), tokenizer)
    raise ValueError(f"unknown format {fmt!r}")


# ------------------------------------------------------------------ reading answers back

_LATEX_LETTERS = {"ss": "ss", "o": "o", "O": "O", "l": "l", "L": "L", "i": "i", "j": "j",
                  "aa": "a", "AA": "A", "ae": "ae", "AE": "AE", "oe": "oe", "OE": "OE"}


def strip_latex(text: str) -> str:
    """Drop LaTeX accents and braces: "L{\\'e}on" -> "Leon", "{\\v{S}}ar{\\'\\i}k" -> "Sarik".
    The matcher compares ASCII-folded names, so dropping an accent loses nothing."""
    text = re.sub(r"\\(ss|aa|AA|ae|AE|oe|OE|o|O|l|L|i|j)(?![A-Za-z])", lambda m: _LATEX_LETTERS[m.group(1)], text)
    text = re.sub(r"\\[`'^\"~=.]", "", text)
    text = re.sub(r"\\[uvHtcdbkr](?:\s+|(?=\{))", "", text)
    text = text.replace("{", "").replace("}", "").replace("~", " ")
    return " ".join(text.split())


def bibtex_field(text: str) -> str:
    """The author field: everything up to the first closing brace at depth 0."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
        elif ch == "}":
            if depth == 0:
                return text[:i]
            depth -= 1
    return text


def parse_bibtex_authors(text: str) -> list[str]:
    """BibTeX names ("Last, First and Last, Jr., First and others") as "First Last"."""
    names = []
    for part in re.split(r"\s+and\s+", strip_latex(bibtex_field(text)).strip()):
        part = part.strip().strip(",").strip()
        if not part or part.lower() == "others":
            continue
        pieces = [p.strip() for p in part.split(",")]
        if len(pieces) == 2 and pieces[1]:
            part = f"{pieces[1]} {pieces[0]}"
        elif len(pieces) == 3 and pieces[2]:
            part = f"{pieces[2]} {pieces[0]} {pieces[1]}"
        names.append(" ".join(part.split()))
    return names


def normalize_answer(fmt: str, text: str) -> str:
    """One answer as the matcher should read it.

    chat: unchanged (semicolon-separated); listing: the first line, which the matcher's comma
    pipeline splits (it also handles "Last, F." lists); BibTeX: "First Last; First Last".
    """
    if fmt in ("chat0", "chat3"):
        return text.strip()
    if fmt == "list3":
        return text.split("\n", 1)[0].strip().rstrip(".").strip()
    if fmt in BIBTEX_FORMATS:
        return "; ".join(parse_bibtex_authors(text))
    raise ValueError(f"unknown format {fmt!r}")


def full_answer(fmt: str, text: str, prefix: str | None = None) -> str:
    """The answer with its prefix name put back in front (for scoring a whole list)."""
    if prefix and fmt in BIBTEX_FORMATS:  # the prefix is the field's start, in BibTeX form
        return normalize_answer(fmt, prefix + text)
    body = normalize_answer(fmt, text)
    if not prefix:
        return body
    sep = "; " if fmt.startswith("chat") else ", "
    return f"{prefix}{sep}{body}" if body else prefix
