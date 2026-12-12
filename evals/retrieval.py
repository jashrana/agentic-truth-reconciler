"""Four ways to find the gold pages in a whole filing, scored by MRR@5, NDCG@5 and Recall@5.

uv run python -m evals.retrieval [--live | --resume]

Filings and the embedding model are downloaded on first use. Only the table-of-contents method
calls an LLM; without its recordings (replay) that row is left blank.
"""

import argparse
import asyncio
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

import httpx
from dotenv import load_dotenv
from pydantic_ai.exceptions import ModelHTTPError, UnexpectedModelBehavior
from pypdf import PdfReader

from agentic_truth_reconciler.llm import LLM, ReplayMiss, load_models
from agentic_truth_reconciler.models import Case

from .rag_helix import EMBED_MODEL, HelixRAGRetriever, fastembed_embedders
from .stair_retriever import parse_toc, retrieve

ROOT = Path(__file__).resolve().parents[1]
FILINGS = ROOT / "data" / "filings"
EMBEDDINGS = ROOT / "data" / "embeddings"
PDF_URL = "https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/{}.pdf"
METHODS = ("flat_bm25", "helix_dense", "helix_hybrid", "stair_toc")
METRICS = ("mrr_at_5", "ndcg_at_5", "recall_at_5")
_K1, _B, _TOP = 1.5, 0.75, 5


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def rank(query: str, pages: list[str]) -> list[int]:
    """Page indexes, best first. Ties keep page order."""
    counts = [Counter(_words(page)) for page in pages]
    lengths = [sum(page.values()) for page in counts]
    mean = sum(lengths) / len(lengths) if lengths else 0
    scores = [0.0] * len(pages)
    for term in set(_words(query)):
        found = sum(term in page for page in counts)
        if not found:
            continue
        idf = math.log(1 + (len(pages) - found + 0.5) / (found + 0.5))
        for index, page in enumerate(counts):
            tf = page[term]
            norm = _K1 * (1 - _B + _B * lengths[index] / mean)
            scores[index] += idf * tf * (_K1 + 1) / (tf + norm)
    return sorted(range(len(pages)), key=lambda index: -scores[index])


def mrr_at_5(ranked: list[int], gold: set[int]) -> float:
    return next((1 / place for place, page in enumerate(ranked[:_TOP], 1) if page in gold), 0.0)


def ndcg_at_5(ranked: list[int], gold: set[int]) -> float:
    gain = sum(1 / math.log2(place + 1) for place, p in enumerate(ranked[:_TOP], 1) if p in gold)
    ideal = sum(1 / math.log2(place + 1) for place in range(1, min(len(gold), _TOP) + 1))
    return gain / ideal if ideal else 0.0


def recall_at_5(ranked: list[int], gold: set[int]) -> float:
    return len(gold & set(ranked[:_TOP])) / len(gold) if gold else 0.0


def pages_of(doc_name: str) -> list[str]:
    """Text of every page of one filing. Downloads the PDF and caches its text if needed."""
    cached = FILINGS / f"{doc_name}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8"))
    path = FILINGS / f"{doc_name}.pdf"
    if not path.exists():
        FILINGS.mkdir(parents=True, exist_ok=True)
        response = httpx.get(PDF_URL.format(doc_name), follow_redirects=True, timeout=120)
        response.raise_for_status()
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(response.content)
        os.replace(temporary, path)
    pages = [page.extract_text() or "" for page in PdfReader(path).pages]
    _write(cached, json.dumps(pages))
    return pages


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def gold_pages(filing_excerpt: str) -> set[int]:
    """The excerpt's page markers. FinanceBench numbers PDF pages from zero."""
    return {int(number) for number in re.findall(r"\[Page (\d+)\]", filing_excerpt)}


def _scores(ranked: list[int], gold: set[int]) -> dict:
    return {
        "top_5": ranked[:_TOP],
        "mrr_at_5": mrr_at_5(ranked, gold),
        "ndcg_at_5": ndcg_at_5(ranked, gold),
        "recall_at_5": recall_at_5(ranked, gold),
    }


async def benchmark(cases: list[Case], pages_of, rag, llm, model: str) -> dict:
    """Rank every case's filing four ways. A method missing any case reports None."""
    pages, trees, per_case, calls = {}, {}, [], []
    for case in sorted(cases, key=lambda c: c.case_id):
        doc = case.doc_name
        if doc not in pages:
            print(f"reading {doc}", flush=True)
            pages[doc] = pages_of(doc)
            # HelixDB's embedded client refuses to run on a thread with an event loop.
            await asyncio.to_thread(rag.add_filing, doc, pages[doc])
            trees[doc] = parse_toc(pages[doc])
        excerpt = next(s for s in case.sources if s.source_type == "filing_excerpt")
        gold = gold_pages(excerpt.content)
        ranked = {
            "flat_bm25": rank(case.question, pages[doc]),
            "helix_dense": await asyncio.to_thread(rag.dense, doc, case.question),
            "helix_hybrid": await asyncio.to_thread(rag.hybrid, doc, case.question),
        }
        try:
            ranked["stair_toc"], telemetry = await retrieve(llm, model, case.question, trees[doc])
            calls.append(telemetry)
        except ReplayMiss:
            ranked["stair_toc"] = None
        except UnexpectedModelBehavior:
            ranked["stair_toc"] = []
        per_case.append(
            {
                "case_id": case.case_id,
                "gold_pages": sorted(gold),
                "methods": {
                    name: None if ranked[name] is None else _scores(ranked[name], gold)
                    for name in METHODS
                },
            }
        )
    methods = {}
    for name in METHODS:
        rows = [c["methods"][name] for c in per_case]
        methods[name] = (
            None
            if any(row is None for row in rows)
            else {metric: sum(r[metric] for r in rows) / len(rows) for metric in METRICS}
        )
    return {
        "cases": len(per_case),
        "filings": len(pages),
        "methods": methods,
        "toc_calls": {
            "recorded": sum(c["methods"]["stair_toc"] is not None for c in per_case),
            "input_tokens": sum(call.input_tokens for call in calls),
            "output_tokens": sum(call.output_tokens for call in calls),
        },
        "per_case": per_case,
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Compare page retrieval methods.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_const", dest="mode", const="live")
    mode.add_argument("--resume", action="store_const", dest="mode", const="resume")
    parser.set_defaults(mode="replay")
    args = parser.parse_args(argv)

    load_dotenv(ROOT / ".env")
    cases = [
        Case.model_validate(case)
        for split in ("clean", "dirty")
        for case in json.loads(
            (ROOT / "evals" / "dataset" / f"{split}_split.json").read_text(encoding="utf-8")
        )
    ]
    rag = HelixRAGRetriever(*fastembed_embedders(EMBEDDINGS), EMBEDDINGS)
    llm = LLM(args.mode, ROOT / "evals" / "recorded_responses")
    model = load_models()[1]
    try:
        report = asyncio.run(benchmark(cases, pages_of, rag, llm, model))
    except ModelHTTPError as exc:
        sys.exit(f"stopped: HTTP {exc.status_code}; recordings are kept, rerun with --resume")
    finally:
        rag.close()
    report["embedding_model"] = EMBED_MODEL

    out = ROOT / "evals" / "reports" / "retrieval.json"
    _write(out, json.dumps(report, indent=2))
    for name, scores in report["methods"].items():
        shown = "not recorded" if scores is None else "  ".join(f"{scores[m]:.3f}" for m in METRICS)
        print(f"{name:14} {shown}")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
