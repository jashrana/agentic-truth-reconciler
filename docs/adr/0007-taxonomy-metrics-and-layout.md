# Concept taxonomy, metrics and package layout

Status: accepted (2026-12-12)

## Taxonomy

A Line-Item Key is `<concept>_<period>`, such as `capex_FY2019`, so planned keys match gold keys exactly. `Concept` is a closed enum covering the 50 `metrics-generated` questions:

`revenue`, `cogs`, `operating_income`, `net_income`, `depreciation_amortization`, `capex`, `cash_from_operations`, `dividends_paid`, `total_assets`, `total_current_assets`, `total_current_liabilities`, `net_ppe`, `inventory`, `accounts_receivable`, `accounts_payable`, `custom_metric` (fallback).

Open vocabulary with fuzzy alignment was rejected because errors could not be attributed. The cost is that the system cannot handle concepts outside the list.

## Metrics

1. **End-to-end accuracy:** within 0.5% of the FinanceBench answer, or within its printed rounding, whichever is looser.
2. **Extraction accuracy:** per claim, value matches gold after unit normalization.
3. **Precision, recall, F1** per Divergence Type, per line item, pooled over all 50 cases, with counts.
4. **Error attribution:** `EXTRACTION_ERROR`, `RECONCILIATION_ERROR`, `FORMULA_ERROR`.
5. **Performance:** p50/p95 latency, sequential vs. parallel speedup, tokens, cost at list price, from the recorded live run.

The report states that each divergence class has only 8-9 perturbed cases, so one miss moves recall by more than 10 points. It also states that printed-rounding tolerance is loose for small ratios: a `0.01` return on assets accepts 0.005 to 0.015.

Added later the same day: BM25 passage ranking scored by MRR@5 and NDCG@5 (standalone: the pipeline is handed the gold pages), Citation Grounding Rate, HITL Routing Precision, and a single-prompt baseline.

## Layout

```text
src/agentic_truth_reconciler/
  models.py  llm.py  formula.py  store.py  api.py
  orchestrator/   planner, dispatcher, pipeline
  agents/         worker, merger, classifier
evals/            dataset/  recorded_responses/  metrics.py  run.py
ui/app.py
tests/
```

## Amendments made while planning

These amend ADR 0003 and ADR 0004, and arose while planning.

- `Plan` gains `answer_unit`, so a USD result can be reported in millions or billions.
- `capex` and `dividends_paid` enter the Formula as magnitudes: filings print them as negative outflows and the planner never sees the sign. Claims and comparisons keep the printed sign.
- Speedup is computed from recorded latencies (sum of all calls vs. critical path), because request pacing would hide it in measured wall-clock time.
- `--resume` runs live but reuses existing recordings, so a spent daily quota does not repeat finished calls.
- Recordings are keyed without the model ID and each stores the model that produced it, so an `.env` model override during recording does not break replay elsewhere.
- A response that never fits its schema is recorded as a failure, so replay fails that case the same way.
- Ledgers carry a few extra rows from the same statement, so workers must pick the right one.
