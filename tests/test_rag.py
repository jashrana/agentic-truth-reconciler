"""HelixDB retrieval on a toy corpus, with word-counting stand-ins for the embedding model."""

import numpy as np
import pytest

from evals.rag_helix import HelixRAGRetriever, chunks, rrf

VOCABULARY = ("capital", "revenue", "inventory")


def vector(text):
    counts = np.array([text.lower().count(word) for word in VOCABULARY], dtype=np.float32) + 0.01
    return counts / np.linalg.norm(counts)


class Embedders:
    def __init__(self):
        self.passages = 0

    def passage(self, texts):
        self.passages += len(texts)
        return np.array([vector(text) for text in texts])

    def query(self, text):
        return vector(text)


PAGES = ["inventory turns and reserves", "capital capital spending plan", "", "revenue by segment"]


@pytest.fixture
def embedders():
    return Embedders()


@pytest.fixture
def retriever(tmp_path, embedders):
    rag = HelixRAGRetriever(embedders.passage, embedders.query, tmp_path)
    rag.add_filing("acme", PAGES)
    rag.add_filing("other", ["capital spending at another company"])
    yield rag
    rag.close()


def test_long_pages_are_split_with_overlap():
    text = " ".join(f"w{i}" for i in range(400))
    parts = chunks(text, size=180, stride=150)
    assert [p.split()[0] for p in parts] == ["w0", "w150", "w300"]
    assert parts[-1].split()[-1] == "w399"
    assert chunks("  � ") == []


def test_reciprocal_rank_fusion_rewards_agreement():
    assert rrf([1, 2, 3], [3, 4, 1])[:2] == [1, 3]
    assert rrf([], [5]) == [5]


def test_dense_search_stays_inside_one_filing(retriever):
    ranked = retriever.dense("acme", "capital")
    assert ranked[0] == 1
    assert sorted(ranked) == [0, 1, 3]  # the empty page has nothing to embed
    assert retriever.dense("other", "capital") == [0]


def test_bm25_search_matches_words(retriever):
    assert retriever.bm25("acme", "revenue segment") == [3]


def test_hybrid_search_combines_both(retriever):
    assert retriever.hybrid("acme", "revenue segment")[0] == 3


def test_a_page_with_several_chunks_is_listed_once(tmp_path, embedders):
    rag = HelixRAGRetriever(embedders.passage, embedders.query, tmp_path)
    rag.add_filing("long", ["capital " * 400, "revenue"])
    assert rag.dense("long", "capital") == [0, 1]
    rag.close()


def test_embeddings_are_cached_on_disk(tmp_path, embedders):
    for _ in range(2):
        rag = HelixRAGRetriever(embedders.passage, embedders.query, tmp_path)
        rag.add_filing("acme", PAGES)
        rag.close()
    assert embedders.passages == 3
