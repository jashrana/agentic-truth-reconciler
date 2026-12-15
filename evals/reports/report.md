# Benchmark report

50 FinanceBench `metrics-generated` cases, 0 failed to run.

## Read this first

- The second source is a **synthetic** ledger built from the gold line items, with perturbations planted by code. These are not real-world disagreements.
- Gold line items and formulas are **model-assisted** (drafted by Claude) and human-reviewed.
- Each perturbed divergence class has only 8-9 cases, so one miss moves recall by more than 10 points.
- Answers match within 0.5% or within their printed rounding. That is loose for small ratios: a `0.01` answer accepts `0.005`-`0.015`.
- Two cases cannot be scored as correct under this rule, because FinanceBench prints a rounded answer with a trailing zero: `financebench_id_04980` (`$4.60` vs 4.6250) and `financebench_id_05718` (`$0.40` vs 0.3890). The ceiling for a perfect run on all 50 is 96%.

## Models used

Case numbers count the cases in id order. Correct is the share of those cases answered correctly.

Recorded 2026-12-15.

| Role | Model | Case numbers | Cases | Correct |
| --- | --- | --- | --- | --- |
| Planner | `google:gemini-3.8-flash` | 1-10 | 10 | 9/10 |
| Planner | `google:gemini-3.5-flash-lite` | 11-50 | 40 | 35/40 |
| Worker | `google:gemini-3.5-flash-lite` | 1-50 | 50 | - |
| Baseline | `google:gemini-3.8-flash` | 1-10 | 10 | 9/10 |
| Baseline | `google:gemini-3.5-flash-lite` | 11-50 | 40 | 27/40 |

The planner and baseline model changed part-way through the run. The pipeline-versus-baseline comparison below therefore mixes models; read the per-model rows above before treating it as one comparison.

## Pipeline and single-prompt baseline

|  | Pipeline | Baseline |
| --- | --- | --- |
| Answer accuracy | 44/50 (88.0%) | 36/50 (72.0%) |
| Dirty cases detected | 25/25 | 22/25 |
| False alarms on clean cases | 2/25 | 3/25 |
| p50 call latency (s) | 2.55 | 2.20 |
| Input tokens | 178655 | 94403 |
| Output tokens | 40853 | 15079 |
| Cost at list price (USD) | 0.1655 | 0.0909 |

## Divergence classification, all cases

| Type | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| CONFIRMED_MATCH | 1.00 | 0.95 | 0.97 | 115 |
| SOURCE_CONFLICT | 0.90 | 1.00 | 0.95 | 9 |
| SILENT_OMISSION | 0.89 | 1.00 | 0.94 | 8 |
| SCHEMA_DRIFT | 0.67 | 1.00 | 0.80 | 8 |

## Divergence classification, dirty split

| Type | Precision | Recall | F1 | Support |
| --- | --- | --- | --- | --- |
| CONFIRMED_MATCH | 1.00 | 0.93 | 0.96 | 42 |
| SOURCE_CONFLICT | 1.00 | 1.00 | 1.00 | 9 |
| SILENT_OMISSION | 0.89 | 1.00 | 0.94 | 8 |
| SCHEMA_DRIFT | 0.80 | 1.00 | 0.89 | 8 |

## Extraction, grounding and review routing

- Extraction accuracy: 276/280 (98.6%) claims
- Citation grounding rate: 96.7% first attempt, 100.0% after retry (271 claims)
- HITL routing precision: 90.0% (10 routed)

## Error attribution

| Stage | Cases |
| --- | --- |
| EXTRACTION_ERROR | 5 |
| RECONCILIATION_ERROR | 0 |
| FORMULA_ERROR | 4 |

## Latency

Sequential and parallel times are computed from recorded latencies (sum of all calls against the critical path); request pacing would hide them in wall-clock time.

- Per case: p50 6.68 s, p95 65.41 s
- Per call: p50 2.55 s, p95 27.59 s
- Sequential 996.9 s, parallel 888.7 s, speedup 1.12x
- Rate-limit wait, not counted above: 655.3 s

## Retrieval

Ranking every page of each filing against its question, 50 cases. Retrieval is measured on its own: the pipeline is handed the gold pages. Embeddings are local (BAAI/bge-small-en-v1.5).

| Method | MRR@5 | NDCG@5 | Recall@5 |
| --- | --- | --- | --- |
| Flat BM25, raw question | 0.051 | 0.058 | 0.100 |
| HelixDB dense vector | 0.577 | 0.589 | 0.720 |
| HelixDB hybrid (vector + BM25) | 0.337 | 0.329 | 0.410 |
| STAIR-inspired table-of-contents selection | 0.980 | 0.961 | 0.960 |

The table-of-contents method is inspired by STAIR (Kumar et al., arXiv:2609.03874) and is not a reimplementation: STAIR is a fine-tuned model that holds a document's structure in its parameters, while here a general LLM reads a table of contents that code extracted. It is also the only method that calls an LLM. Its heading rules were developed against these same filings, with no holdout. Each of these questions names a financial statement, which favors picking sections by title; do not expect the same score on open-ended questions.

## Cases with an error

| Case | Split | Truth | Answer | Stage |
| --- | --- | --- | --- | --- |
| financebench_id_03473 | dirty | 0.01 | 1.4649 | EXTRACTION_ERROR |
| financebench_id_03849 | dirty | 7.9% | 7.8701 | EXTRACTION_ERROR |
| financebench_id_04980 | dirty | $4.60 | 4.6250 | FORMULA_ERROR |
| financebench_id_05718 | clean | $0.40 | 0.3890 | FORMULA_ERROR |
| financebench_id_06272 | dirty | 0.8 | 79.8156 | FORMULA_ERROR |
| financebench_id_08135 | dirty | 30.8% | 30.7963 | EXTRACTION_ERROR |
| financebench_id_10130 | clean | 63.86 | 63.8634 | EXTRACTION_ERROR |
| financebench_id_10136 | dirty | 0.54 | 54.0317 | FORMULA_ERROR |
| financebench_id_10420 | clean | -0.02 | -1.4160 | EXTRACTION_ERROR |
