# Agentic Truth Reconciler

A multi-source reconciliation engine. Given a financial question, it plans the line items it needs, extracts each from two sources in parallel with a verbatim, page-cited quote, classifies every disagreement deterministically, computes the answer with a safe formula evaluator, and routes real conflicts to a human review queue. Benchmarked on 50 [FinanceBench](https://huggingface.co/datasets/PatronusAI/financebench) questions.

## Results

50 cases (25 clean, 25 dirty with one planted divergence each), Gemini models, recorded once and replayable offline.

| | Pipeline | Single-prompt baseline |
| --- | --- | --- |
| Answer accuracy | **44/50 (88.0%)** | 36/50 (72.0%) |
| Dirty cases detected | **25/25** | 22/25 |
| False alarms on clean cases | 2/25 | 3/25 |
| Quotes grounded in the source | 96.7% first try, **100%** after one retry (271 claims) | not measured |
| Cost at list price | $0.17 | $0.09 |

Divergence classification on the dirty split: `SOURCE_CONFLICT` P 1.00 / R 1.00, `SILENT_OMISSION` P 0.89 / R 1.00, `SCHEMA_DRIFT` P 0.80 / R 1.00 (8-9 cases per class, so one miss moves recall by more than 10 points). Full report: [`evals/reports/report.md`](evals/reports/report.md).

**Read before quoting these numbers.**

- **The comparison mixes models.** The first 10 cases ran their planner and baseline on `gemini-3.8-flash`; the other 40 on `gemini-3.5-flash-lite` after the first model's free-tier daily quota ran out. Workers used `gemini-3.5-flash-lite` throughout. On the 40 flash-lite cases alone: pipeline 35/40, baseline 27/40.
- **The second source is synthetic.** The "internal ledger" is built from the gold line items, with disagreements planted by code. These are not real-world data conflicts.
- **The gold line items and formulas are model-assisted** (drafted by Claude, human-reviewed).
- **The accuracy ceiling is 96%, not 100%.** Two answers cannot be matched under the scoring rule (`financebench_id_04980`: `$4.60` printed for 4.6250; `financebench_id_05718`: `$0.40` for 0.3890). Of the six wrong answers, four share one planner habit: answering a ratio as a percentage. The [notebook](notebooks/architecture_and_eval_walkthrough.ipynb) walks through each.
- **Parallelism buys little here: 1.12x.** Each case has two sources and the planner runs first. Computed from recorded call latencies, not wall-clock time.

### Finding the evidence page in a whole filing (44 filings, 50 questions)

| Method | MRR@5 | NDCG@5 | Recall@5 |
| --- | --- | --- | --- |
| Flat BM25, raw question | 0.051 | 0.058 | 0.100 |
| HelixDB dense vector | 0.577 | 0.589 | 0.720 |
| HelixDB hybrid (vector + BM25) | 0.337 | 0.329 | 0.410 |
| STAIR-inspired table-of-contents selection | **0.980** | 0.961 | 0.960 |

The last row is *inspired by* [STAIR](https://arxiv.org/abs/2609.03874), not a reimplementation: STAIR is a fine-tuned model that holds document structure in its parameters, while here a general LLM picks sections from a table of contents that code extracted. It is the only method that calls an LLM, all 50 questions name a financial statement (which suits choosing by title), and its heading rules were developed on these same filings with no holdout. Treat 0.98 as an upper bound. Retrieval is measured on its own; the pipeline is handed the gold pages.

## How it works

```mermaid
flowchart LR
    Q[Question] --> P["Planner (LLM)<br/>line items + formula"]
    P --> WA["Worker A (LLM)<br/>SEC filing excerpt"]
    P --> WB["Worker B (LLM)<br/>synthetic ledger"]
    WA -->|".scratch/worker_A.json"| M["Deterministic merge<br/>normalise units, classify"]
    WB -->|".scratch/worker_B.json"| M
    M -->|SOURCE_CONFLICT| H[("SQLite<br/>HITL queue + audit")]
    M --> F["Formula evaluator<br/>(AST allow-list)"]
    H -->|human resolves| F
    F --> R["Answer + is_provisional"]
```

- **Plan first.** One planner call turns the question into line-item keys and a formula, so the workers cannot disagree on names ([ADR 0003](docs/adr/0003-plan-then-dispatch-schema.md)).
- **Isolated parallel workers.** One worker per source, bounded by a semaphore, each writing only its own `.scratch/<run_id>/worker_<source>.json`.
- **Grounded claims.** Every claim carries the source id, page and a verbatim quote that must appear in the source and contain the number; a failure gets one retry, then the claim is marked invalid.
- **No LLM in the verdict.** Units are normalised, then each key is exactly one of `CONFIRMED_MATCH` (agree within 0.5%), `SOURCE_CONFLICT` (queued for a human), `SILENT_OMISSION` or `SCHEMA_DRIFT` (renamed line, shifted period or unit scale) ([ADR 0004](docs/adr/0004-divergence-rules-and-provisional-fallback.md)).
- **Provisional answers.** A conflict uses the filing's value, marks the answer provisional and queues a review; resolving it recomputes the answer and writes an audit row.
- **Record and replay.** Every model call is recorded by a hash of its prompt, so the whole benchmark replays offline with no key and no cost ([ADR 0005](docs/adr/0005-llm-provider-and-replay.md)). Live calls are paced, retried with backoff, and stop cleanly on a daily quota.

Design decisions: [`docs/adr/`](docs/adr/). Guided tour with a replayed trace of a clean and a conflicting case: [`notebooks/architecture_and_eval_walkthrough.ipynb`](notebooks/architecture_and_eval_walkthrough.ipynb).

## Quickstart

Python 3.12 and [uv](https://docs.astral.sh/uv/). Nothing below needs an API key.

```bash
uv sync
uv run pytest                    # offline: every model call is mocked
uv run ruff check .

uv run python -m evals.run       # replay all 50 cases; rewrites evals/reports/ and data/benchmark.db
uv run streamlit run ui/app.py   # 127.0.0.1:8501: results dashboard (docs/dashboard.html) and the review queue
uv run uvicorn agentic_truth_reconciler.api:app   # http://127.0.0.1:8000/docs
```

The dashboard keeps its review queue in `data/reconciler.db`, separate from the benchmark's `data/benchmark.db`, so re-running the benchmark never discards a human's resolutions. Conflicts reach it through the API's `POST /reconcile`; resolve them in the Review queue tab.

The API has `GET /reviews`, `POST /reviews/{id}/resolve`, `GET /results/{run_id}` and `POST /reconcile` (a benchmark `case_id`, or a whole `case`; `mode` is `replay`, `resume` or `live`). It has **no authentication**: run it locally (the `docker run` line below publishes on loopback only). `mode` `resume` and `live` spend your model key (and `live` overwrites recordings), so they answer 403 unless the server is started with `RECONCILER_ALLOW_LIVE=1`.

```bash
docker build -t agentic-truth-reconciler .
docker run -p 127.0.0.1:8000:8000 -v reconciler-data:/app/data agentic-truth-reconciler
```

**Recording new model calls** (needs a [Gemini key](https://aistudio.google.com/) in `.env` as `GEMINI_API_KEY`):

```bash
uv run python -m evals.run --live --resume         # calls only what is not yet recorded
uv run python -m evals.run --live --resume --case financebench_id_03029   # one case: prints its report, writes no report files
uv run python -m evals.retrieval --resume          # the 4-way retrieval comparison
```

Models come from `PLANNER_MODEL` / `WORKER_MODEL` (defaults `google:gemini-3.8-flash` and `google:gemini-3.5-flash-lite`). Free-tier limits apply: `MAX_CONCURRENT_LLM_CALLS` (3) and `LLM_MIN_INTERVAL_SEC` (4.5) pace the calls. The retrieval comparison also downloads 44 10-K PDFs and a small embedding model on first use.

## Layout

| Path | What |
| --- | --- |
| `src/agentic_truth_reconciler/` | models, planner, workers, merge and classifier, formula evaluator, SQLite store, FastAPI app |
| `evals/` | benchmark runner, metrics, baseline, retrieval comparison, dataset, recorded responses, reports |
| `ui/app.py` | Streamlit app: the dashboard page and the review queue |
| `notebooks/` | executed walkthrough |
| `docs/adr/`, `CONTEXT.md` | decisions and glossary |

## Data and attribution

Questions, evidence excerpts and answers come from **[PatronusAI/financebench](https://huggingface.co/datasets/PatronusAI/financebench)** (Islam et al., 2023, "FinanceBench: A New Benchmark for Financial Question Answering"), licensed **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**. The files under `evals/dataset/` and the recorded responses in `evals/recorded_responses/` contain material adapted from it (excerpts reformatted, a synthetic ledger added), so they stay **non-commercial** under that licence. The 10-K filings are public SEC documents and are not redistributed here (`data/filings/` is git-ignored).

This project is not affiliated with Patronus AI.
