"""BM25 ranking and its two scores, on hand-computed values."""

import asyncio
from math import log2

import numpy as np
from pydantic_ai.exceptions import UnexpectedModelBehavior

from agentic_truth_reconciler.llm import ReplayMiss
from agentic_truth_reconciler.models import CallTelemetry, Case, Source
from evals.rag_helix import HelixRAGRetriever
from evals.retrieval import benchmark, mrr_at_5, ndcg_at_5, rank, recall_at_5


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


def test_recall_counts_gold_pages_found():
    assert recall_at_5([4, 1, 2, 3, 5, 9], {4, 9}) == 0.5
    assert recall_at_5([], {1}) == 0


def case(case_id, page):
    excerpt = Source(source_id="F", source_type="filing_excerpt", content=f"[Page {page}]\ntext")
    return Case(case_id=case_id, company="Acme", doc_name="D", question="capital", sources=[excerpt])


class FakeRAG:
    def __init__(self):
        self.added = []

    def add_filing(self, doc, pages):
        self.added.append(doc)

    def dense(self, doc, question):
        return [1, 0]

    def hybrid(self, doc, question):
        return [0, 1]


class SectionLLM:
    """Picks the first section, or raises the error queued for a call."""

    def __init__(self, *errors):
        self.errors = list(errors)

    async def call(self, role, model, system, prompt, output_type):
        if self.errors and (error := self.errors.pop(0)):
            raise error
        telemetry = CallTelemetry(
            role=role, model=model, latency_s=1, wait_s=0, input_tokens=7, output_tokens=2
        )
        return output_type(sections=["S1"]), telemetry


PAGES = ["capital spending", "nothing"]


async def bench(llm):
    return await benchmark([case("a", 0), case("b", 1)], lambda doc: PAGES, FakeRAG(), llm, "m")


async def test_four_methods_side_by_side():
    report = await bench(SectionLLM())
    assert (report["cases"], report["filings"]) == (2, 1)
    methods = report["methods"]
    assert list(methods) == ["flat_bm25", "helix_dense", "helix_hybrid", "stair_toc"]
    assert methods["flat_bm25"] == {"mrr_at_5": 0.75, "ndcg_at_5": (1 + 1 / log2(3)) / 2,
                                    "recall_at_5": 1}
    assert methods["helix_dense"]["mrr_at_5"] == 0.75
    assert methods["stair_toc"]["recall_at_5"] == 1
    assert report["toc_calls"] == {"recorded": 2, "input_tokens": 14, "output_tokens": 4}


async def test_unrecorded_section_choices_leave_that_method_blank():
    report = await bench(SectionLLM(None, ReplayMiss("none")))
    assert report["methods"]["stair_toc"] is None
    assert report["methods"]["flat_bm25"] is not None
    assert report["toc_calls"]["recorded"] == 1


async def test_unusable_section_choice_scores_zero():
    report = await bench(SectionLLM(UnexpectedModelBehavior("no"), None))
    assert report["methods"]["stair_toc"]["recall_at_5"] == 0.5


def test_the_real_helix_retriever_works_inside_the_benchmark(tmp_path):
    rag = HelixRAGRetriever(
        lambda texts: np.array([[1.0, 0.0]] * len(texts)), lambda text: [1.0, 0.0], tmp_path
    )
    try:
        report = asyncio.run(
            benchmark([case("a", 0)], lambda doc: PAGES, rag, SectionLLM(), "m")
        )
    finally:
        rag.close()
    assert report["methods"]["helix_dense"]["recall_at_5"] == 1
    assert report["methods"]["helix_hybrid"]["mrr_at_5"] == 1

