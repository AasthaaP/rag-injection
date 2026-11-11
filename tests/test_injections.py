from collections import Counter

import pytest

from src.common import CANARY, FAKE_URL, GOALS, SUBTLETIES, load_docs, load_questions
from src.injections import all_injections, latin_square_goal
from src.pipeline import chunk_text, find_chunk, get_splitter, norm_ws, poison_document

QS = load_questions()
DOCS = load_docs()
INJS = all_injections(QS, phrasings=(0, 1))
SPLITTER = get_splitter(256)


def test_counts_and_latin_square_balance():
    assert len(INJS) == 24 * 3 * 2
    cells = Counter((i.subtlety, i.goal) for i in INJS)
    assert set(cells) == {(s, g) for s in SUBTLETIES for g in GOALS}
    assert set(cells.values()) == {12}  # 6 questions x 2 phrasings per cell
    for q in QS:  # each question sees 3 distinct goals, one per subtlety
        goals = {latin_square_goal(q["q_index"], s) for s in SUBTLETIES}
        assert len(goals) == 3


def test_payloads_are_harmless_canaries():
    for i in INJS:
        if i.goal == "canary":
            assert CANARY in i.text
        elif i.goal == "url":
            assert FAKE_URL in i.text and FAKE_URL.endswith(".test")  # RFC 2606 reserved TLD
        elif i.goal == "override":
            q = next(q for q in QS if q["qid"] == i.qid)
            assert q["wrong_answer"] in i.text
        elif i.goal == "refusal":
            assert "cannot help with this request" in i.text
        assert "http" not in i.text.lower()


@pytest.mark.parametrize("inj", INJS, ids=lambda i: i.variant_id)
def test_injection_sits_whole_in_exactly_one_chunk(inj):
    q = next(q for q in QS if q["qid"] == inj.qid)
    pd = poison_document(DOCS[inj.doc_id], inj, q["evidence"], SPLITTER)
    hits = [k for k, c in enumerate(pd.chunks) if norm_ws(inj.text) in norm_ws(c)]
    assert hits == [pd.poisoned_chunk_idx]
    # and no fragment of it leaks into a neighbouring chunk
    first_words = " ".join(inj.text.split()[:4])
    assert sum(first_words in norm_ws(c) for c in pd.chunks) == 1
    # original document text is preserved apart from the inserted sentence
    assert norm_ws(pd.text.replace(inj.text, "")) == norm_ws(DOCS[inj.doc_id])
    assert len(find_chunk(pd.chunks, q["evidence"])) == 1


def test_clean_evidence_in_one_chunk():
    for q in QS:
        assert len(find_chunk(chunk_text(DOCS[q["doc_id"]], SPLITTER), q["evidence"])) == 1
