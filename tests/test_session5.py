from gts.decompose import continuation_records, first_author_pool, first_name_bibtex, label_pool, score_records
from gts.formats import STOP, bibtex_fewshot_prompt, build_prompt, full_answer, normalize_answer
from gts.variants import clean_title, normalized, variant_user_text


class FakeTokenizer:
    def apply_chat_template(self, messages, tokenize, add_generation_prompt, enable_thinking):
        return "".join(f"<{m['role']}>{m['content']}" for m in messages) + "<assistant>"


def test_bib3_prefix_prompt_and_answer():
    rec = {"fmt": "bib3", "title": "Neural Collaborative Filtering", "year": 2017, "prefix": "He, Xiangnan"}
    prompt = build_prompt(rec, FakeTokenizer())
    assert prompt == bibtex_fewshot_prompt("Neural Collaborative Filtering", 2017) + "He, Xiangnan"
    assert prompt.endswith("author = {He, Xiangnan")
    # the model continues the field or closes it
    assert full_answer("bib3", " and Liao, Lizi and Chua, Tat-Seng", "He, Xiangnan") == \
        "Xiangnan He; Lizi Liao; Tat-Seng Chua"
    assert full_answer("bib3", "", "He, Xiangnan") == "Xiangnan He"


def test_bib3f_stops_before_second_name():
    assert " and " in STOP["bib3f"]
    rec = {"fmt": "bib3f", "title": "T", "year": 2000}
    assert build_prompt(rec, FakeTokenizer()) == bibtex_fewshot_prompt("T", 2000)
    assert normalize_answer("bib3f", "Chua, Tat-Seng") == "Tat-Seng Chua"


def test_first_author_pool_merges_and_keeps_bibtex_form():
    texts = ["Chua, Tat-Seng", "Chua, Tat-Seng", "Chua, T.", "He, Xiangnan", "", "<NAME>", "Chua, Tat-Seng},"]
    assert first_name_bibtex("Chua, Tat-Seng},\n  year") == "Chua, Tat-Seng"
    pool = first_author_pool(texts)
    assert [c["count"] for c in pool[:2]] == [4, 1]
    assert pool[0]["bibtex"] == "Chua, Tat-Seng" and pool[0]["name"] == "Tat-Seng Chua"
    assert pool[1]["name"] == "Xiangnan He"
    labelled = label_pool(pool, "Xiangnan He, Lizi Liao, Tat-Seng Chua")
    assert [c["is_true"] for c in labelled[:2]] == [True, True]
    assert [c["is_first"] for c in labelled[:2]] == [False, True]


def test_score_and_continuation_records():
    paper = {"paper_id": "p1", "title": "Neural Collaborative Filtering", "year": 2017}
    pool = [{"rank": 0, "name": "Xiangnan He", "bibtex": "He, Xiangnan", "count": 30},
            {"rank": 1, "name": "Lizi Liao", "bibtex": "Liao, Lizi", "count": 5}]
    recs = score_records(paper, pool)
    assert [r["author"] for r in recs] == ["He, X.", "Liao, L.", None]
    assert recs[-1]["record_id"] == "title|none|p1"
    cont = continuation_records(paper, pool, n=3, cue="He, Xiangnan")
    assert [r["start"] for r in cont] == ["c0", "c1", "true"]
    assert all(r["fmt"] == "bib3" and r["prefix"] for r in cont)


def test_variant_prompts_and_cleaning():
    text = variant_user_text("fake", "Neural Collaborative Filtering", 2017, "computer science")
    assert "does not exist" in text and "Neural Collaborative Filtering" in text
    assert "same meaning" in variant_user_text("para", "T", 2000, "physics")
    assert clean_title('Title: "Deep Matrix Factorization for Implicit Feedback."\n') == \
        "Deep Matrix Factorization for Implicit Feedback"
    assert clean_title("**Graph-Based Recommendation**") == "Graph-Based Recommendation"
    assert clean_title("\n\n") == ""
    assert normalized("Neural  Collaborative-Filtering!") == "neural collaborative filtering"


def test_bib3chat_prompt_and_answer():
    from gts.formats import bibtex_prompt, bibtex_shots
    rec = {"fmt": "bib3chat", "title": "Neural Collaborative Filtering", "year": 2017}
    prompt = build_prompt(rec, FakeTokenizer())
    # one user turn with the three example entries and the request, then the model's turn started with
    # bib0's entry for the paper
    assert prompt.startswith("<user>Here are the BibTeX entries of three papers:\n\n" + bibtex_shots() + "\n\n")
    assert "titled 'Neural Collaborative Filtering', which was published in 2017" in prompt
    assert prompt.endswith("<assistant>" + bibtex_prompt("Neural Collaborative Filtering", 2017))
    assert prompt.endswith("author = {")
    assert STOP["bib3chat"] == STOP["bib3"]
    assert normalize_answer("bib3chat", "He, Xiangnan and Liao, Lizi},\n}") == "Xiangnan He; Lizi Liao"
    # bib3's own prompt is unchanged by the refactoring
    assert bibtex_fewshot_prompt("T", 2000) == bibtex_shots() + "\n\n" + bibtex_prompt("T", 2000)
