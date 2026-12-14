import sys
import types

from gts.formats import (FEWSHOT, STOP, build_prompt, full_answer, normalize_answer, parse_bibtex_authors,
                         strip_latex)
from gts.matching import split_answer


class FakeTokenizer:
    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        return "".join(f"<{m['role']}>{m['content']}" for m in messages) + "<assistant>"


def test_strip_latex():
    assert strip_latex("L{\\'e}on") == "Leon"
    assert strip_latex("G{\\\"o}del") == "Godel"
    assert strip_latex("{\\v{S}}ar{\\'\\i}k") == "Sarik"
    assert strip_latex("Fran{\\c{c}}ois") == "Francois"
    assert strip_latex("Erd{\\H{o}}s") == "Erdos"
    assert strip_latex("S{\\o}ren") == "Soren"
    assert strip_latex("Stra{\\ss}e") == "Strasse"
    assert strip_latex("Jean~Paul") == "Jean Paul"


def test_parse_bibtex_authors():
    text = "LeCun, Yann and Bottou, L{\\'e}on and Bengio, Yoshua and others"
    assert parse_bibtex_authors(text) == ["Yann LeCun", "Leon Bottou", "Yoshua Bengio"]
    assert parse_bibtex_authors("King, Jr., Martin Luther and Yann LeCun") == ["Martin Luther King Jr.", "Yann LeCun"]
    # the field ends at the first closing brace at depth 0, accents nest inside it
    assert parse_bibtex_authors("Ren{\\'e}, Jean and Doe, John},\n  journal = {X}") == ["Jean Rene", "John Doe"]
    assert parse_bibtex_authors("") == []


def test_normalize_answer_is_split_correctly():
    assert normalize_answer("list3", " Yann LeCun, Léon Bottou, Yoshua Bengio\nTitle: x") == \
        "Yann LeCun, Léon Bottou, Yoshua Bengio"
    assert split_answer(normalize_answer("list3", " Yann LeCun, Léon Bottou and Patrick Haffner.")) == \
        ["Yann LeCun", "Léon Bottou", "Patrick Haffner"]
    bib = normalize_answer("bib0", "Olds, D. and Eckenrode, John and Kitzman, Harriet J.},\n")
    assert split_answer(bib) == ["D. Olds", "John Eckenrode", "Harriet J. Kitzman"]
    assert normalize_answer("chat0", " A. B; C. D ") == "A. B; C. D"
    assert full_answer("list3", " Léon Bottou, Yoshua Bengio", "Yann LeCun") == "Yann LeCun, Léon Bottou, Yoshua Bengio"
    assert full_answer("chat0", " Léon Bottou", "Yann LeCun") == "Yann LeCun; Léon Bottou"
    assert full_answer("chat0", "", "Yann LeCun") == "Yann LeCun"


def test_build_prompt_formats():
    tok = FakeTokenizer()
    rec = {"title": "Gradient-based learning applied to document recognition", "year": 1998}
    chat0 = build_prompt(rec | {"fmt": "chat0"}, tok)
    assert chat0.startswith("<system>") and chat0.endswith("<assistant>") and "'Gradient-based" in chat0
    assert build_prompt(rec | {"fmt": "chat0", "prefix": "Yann LeCun"}, tok) == chat0 + "Yann LeCun;"
    chat3 = build_prompt(rec | {"fmt": "chat3"}, tok)
    assert chat3.count("<user>") == 4 and chat3.count("<assistant>") == 4
    assert "<assistant>Simon Baker; Takeo Kanade<user>" in chat3
    list3 = build_prompt(rec | {"fmt": "list3"}, tok)
    assert list3.endswith("Title: Gradient-based learning applied to document recognition\nYear: 1998\nAuthors:")
    assert list3.count("Authors:") == 4 and "Authors: Jiang Deng, Mingming Li, Yong Wang\n\n" in list3
    assert build_prompt(rec | {"fmt": "list3", "prefix": "Yann LeCun"}, tok) == list3 + " Yann LeCun,"
    bib = build_prompt(rec | {"fmt": "bib0"}, tok)
    assert bib == ("@article{paper,\n  title = {Gradient-based learning applied to document recognition},\n"
                   "  year = {1998},\n  author = {")
    bib3 = build_prompt(rec | {"fmt": "bib3"}, tok)
    assert bib3.endswith("},\n}\n\n" + bib) and bib3.count("@article{") == 4
    assert "  author = {Baker, Simon and Kanade, Takeo},\n}\n\n@article{paper2," in bib3
    assert "{He, Xiangnan and Chua, Tat-Seng}" in bib3
    assert normalize_answer("bib3", "Deng, Jiang and Li, Mingming},\n") == "Jiang Deng; Mingming Li"
    assert STOP["list3"] == ["\n"] and STOP["chat0"] is None and STOP["bib3"] == STOP["bib0"]
    assert all(e["paper_id"] for e in FEWSHOT)


def test_run_prompts_with_a_fake_engine(tmp_path, monkeypatch):
    from gts.generate import paper_seed, read_chunks, run_prompts

    fake_vllm = types.ModuleType("vllm")
    fake_vllm.SamplingParams = lambda **kw: kw
    monkeypatch.setitem(sys.modules, "vllm", fake_vllm)
    seen = {}

    class Engine:
        def get_tokenizer(self):
            return FakeTokenizer()

        def generate(self, prompts, params, use_tqdm=False):
            seen["prompts"], seen["params"] = prompts, params
            return [types.SimpleNamespace(outputs=[types.SimpleNamespace(text=" A B, C D", finish_reason="stop",
                                                                         token_ids=[1, 2, 3])] * p["n"])
                    for p in params]

    records = [{"record_id": "list3|p1", "paper_id": "p1", "fmt": "list3", "title": "T", "year": 2000},
               {"record_id": "bib0|p2", "paper_id": "p2", "fmt": "bib0", "title": "U", "year": 2001}]
    run_prompts(Engine(), records, tmp_path / "out", mode="m", n=2, temperature=1.0, chunk_size=10,
                log=lambda m: None)
    rows = read_chunks(tmp_path / "out")
    assert [r["record_id"] for r in rows] == ["list3|p1", "bib0|p2"] and rows[0]["texts"] == [" A B, C D"] * 2
    assert seen["params"][0]["stop"] == ["\n"] and seen["params"][1]["stop"] == STOP["bib0"]
    assert seen["params"][0]["seed"] == paper_seed("p1", "m")
    assert seen["prompts"][1].endswith("author = {")
