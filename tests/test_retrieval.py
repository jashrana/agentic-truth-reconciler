"""BM25 ranking and its two scores, on hand-computed values."""

from math import log2

from evals.retrieval import mrr_at_5, ndcg_at_5, rank


def test_only_relevant_page_ranked_second():
    assert mrr_at_5([7, 3, 1], {3}) == 0.5
    assert ndcg_at_5([7, 3, 1], {3}) == 1 / log2(3)


def test_nothing_relevant_in_the_top_five():
    assert mrr_at_5([1, 2, 3, 4, 5, 6], {6}) == 0
    assert ndcg_at_5([1, 2, 3, 4, 5, 6], {6}) == 0


def test_two_relevant_pages_ranked_first_and_second():
    assert ndcg_at_5([4, 9, 1], {4, 9}) == 1


def test_bm25_prefers_the_page_with_the_query_terms():
    pages = ["revenue by segment", "property, plant and equipment, net", "equipment leases"]
    assert rank("Net property plant and equipment?", pages)[:2] == [1, 2]


def test_equal_scores_keep_page_order():
    assert rank("zzz", ["a", "b", "c"]) == [0, 1, 2]
