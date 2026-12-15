# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: a portfolio viewer (recruiter, hiring manager, or engineer) who opens the dashboard or README to judge the author's engineering. They need to see within minutes that the pipeline works, how it was measured, and where it falls short. Confirmed by the author.

Secondary, implied by the product's workflow rather than separately confirmed: a finance reviewer who resolves `SOURCE_CONFLICT` items in the review queue.

## Product Purpose

A multi-source reconciliation engine for financial facts. Given a question, it plans the line items it needs, extracts each from two sources in parallel with a page-cited verbatim quote, classifies every disagreement deterministically, computes the answer with a safe formula evaluator, and routes real conflicts to a human review queue.

It is a portfolio and research demo, not a production system. Success is a credible, reproducible result: the 50-case FinanceBench benchmark replays offline with no key and no cost, and its caveats are stated next to its numbers.

## Positioning

The verdict on a disagreement is made by code, not a model. The model only plans and extracts; every claim carries its source id, page and a quote that must appear verbatim in the source, and every human resolution is written to an audit trail. A single-prompt baseline answers the same questions for comparison.

## Operating Context

- Local use: Streamlit dashboard on 127.0.0.1, FastAPI on loopback, no authentication.
- Replay by default. Live model calls need a Gemini key and are gated.
- Review queue persists in `data/reconciler.db`, separate from benchmark output in `data/benchmark.db`.
- The viewer usually arrives through the repository: README, executed notebook, then the dashboard.

## Capabilities and Constraints

- Four divergence types, exactly one per reconciled metric: `CONFIRMED_MATCH`, `SOURCE_CONFLICT`, `SILENT_OMISSION`, `SCHEMA_DRIFT`. No others exist.
- Dashboard tabs: Review queue, Replay a case, Benchmark and retrieval.
- Source B is a synthetic ledger derived from FinanceBench evidence, with planted disagreements. It is not an independent filing or XBRL feed, and every report must say so.
- Terminology is fixed in `CONTEXT.md` (Case, Source, Line Item, Claim, Plan, Provisional, HITL Review Item, and the rest).
- Stack is Python 3.12, Streamlit with Plotly, FastAPI, SQLite. Charts are built in `src/agentic_truth_reconciler/charts.py` and shared by the dashboard and the notebook.
- Dataset is CC BY-NC 4.0, so derived data stays non-commercial. The project is not affiliated with Patronus AI.

## Brand Commitments

Project name: Agentic Truth Reconciler. Author: Jash Prakash Rana. No logo or other brand assets exist.

## Evidence on Hand

- `evals/reports/report.md` and `report.json`: 50-case results. Pipeline 44/50 (88.0%), baseline 36/50 (72.0%). Dirty cases detected 25/25 against 22/25. False alarms 2/25 against 3/25. Quote grounding 96.7% first attempt, 100% after retry.
- `evals/reports/retrieval.json`: MRR@5 of 0.051 (BM25), 0.577 (dense), 0.337 (hybrid), 0.980 (ToC selection).
- `notebooks/architecture_and_eval_walkthrough.ipynb`: executed walkthrough with a replayed clean and conflicting case.
- `docs/adr/`: design decisions.
- Not on hand, and not to be invented: real-world (non-synthetic) source conflicts, user testimonials, production deployments.
- The reported numbers carry stated caveats: mixed models across cases, a synthetic second source, a 96% accuracy ceiling, and a 1.12x concurrency speedup. Future work must keep them next to the numbers.

## Product Principles

- Show the measurement and its limits together. A number without its caveat is not shown.
- Every value traces to evidence: source, page, verbatim quote.
- The model proposes and code decides; humans resolve conflicts.
- Reproducible without a key. Anyone can replay the benchmark offline.
- State what is synthetic, model-assisted or unfinished.

## Accessibility & Inclusion

No product-specific requirement established.
