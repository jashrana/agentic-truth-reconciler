"""BM25 page ranking over whole filings, scored by MRR@5 and NDCG@5.

uv run python -m evals.retrieval    # downloads the filings on first use
"""

import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import httpx
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
FILINGS = ROOT / "data" / "filings"
PDF_URL = "https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/{}.pdf"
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


def pages_of(doc_name: str) -> list[str]:
    """Text of every page of one filing, downloading the PDF if it is not here."""
    path = FILINGS / f"{doc_name}.pdf"
    if not path.exists():
        FILINGS.mkdir(parents=True, exist_ok=True)
        response = httpx.get(PDF_URL.format(doc_name), follow_redirects=True, timeout=120)
        response.raise_for_status()
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_bytes(response.content)
        os.replace(temporary, path)
    return [page.extract_text() or "" for page in PdfReader(path).pages]


def gold_pages(filing_excerpt: str) -> set[int]:
    """The excerpt's page markers. FinanceBench numbers PDF pages from zero."""
    return {int(number) for number in re.findall(r"\[Page (\d+)\]", filing_excerpt)}


def main() -> None:
    cases = []
    for split in ("clean", "dirty"):
        path = ROOT / "evals" / "dataset" / f"{split}_split.json"
        cases += json.loads(path.read_text(encoding="utf-8"))
    pages, per_case = {}, []
    for case in sorted(cases, key=lambda c: c["case_id"]):
        doc = case["doc_name"]
        if doc not in pages:
            print(f"reading {doc}", flush=True)
            pages[doc] = pages_of(doc)
        excerpt = next(s for s in case["sources"] if s["source_type"] == "filing_excerpt")
        gold = gold_pages(excerpt["content"])
        ranked = rank(case["question"], pages[doc])
        per_case.append(
            {
                "case_id": case["case_id"],
                "gold_pages": sorted(gold),
                "top_5": ranked[:_TOP],
                "mrr_at_5": mrr_at_5(ranked, gold),
                "ndcg_at_5": ndcg_at_5(ranked, gold),
            }
        )
    report = {
        "cases": len(per_case),
        "filings": len(pages),
        "mrr_at_5": sum(c["mrr_at_5"] for c in per_case) / len(per_case),
        "ndcg_at_5": sum(c["ndcg_at_5"] for c in per_case) / len(per_case),
        "per_case": per_case,
    }
    out = ROOT / "evals" / "reports" / "retrieval.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(out.name + ".tmp")
    temporary.write_text(json.dumps(report, indent=2), encoding="utf-8")
    os.replace(temporary, out)
    print(f"MRR@5 {report['mrr_at_5']:.3f}  NDCG@5 {report['ndcg_at_5']:.3f}  -> {out}")


if __name__ == "__main__":
    main()
