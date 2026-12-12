# Agentic Truth Reconciler

Reconciles the same financial facts across multiple sources and classifies where they diverge.

**Source B in this benchmark is a controlled synthetic ledger derived from FinanceBench evidence.** It is not an independent filing or a live XBRL feed. Every benchmark report must state this.

## Language

**Case**:
One benchmark unit: a set of sources about one company filing, reconciled together.

**Source**:
A single document or data view that asserts financial facts. Each source is processed in isolation from the others.

**Filing Excerpt** (Source A):
The unstructured SEC filing evidence text taken from FinanceBench.
_Avoid_: PDF source, primary text

**Synthetic Ledger** (Source B):
A structured table of line items (label, value, unit, fiscal period, source document ID) derived from the Filing Excerpt. Contains no question text, answers or hints.
_Avoid_: XBRL summary, fact sheet, secondary filing

**Line Item**:
A single named financial fact for one fiscal period, such as FY2019 capital expenditure. It is the unit of reconciliation; the Synthetic Ledger holds one per row.
_Avoid_: metric, field

**Line-Item Key**:
The identifier that names the same Line Item across sources and in the Formula, such as `capex_FY2019`: a Concept and a fiscal period.

**Concept**:
One entry in the closed list of financial quantities the system knows, such as `capex` or `revenue`.
_Avoid_: tag, metric name

**Plan**:
The Line-Item Keys a case needs, with their descriptions and periods, plus the Formula. Written from the question before any source is read.

**Claim**:
What one source asserts about one Line-Item Key, including that it says nothing, with the source ID and a verbatim evidence quote.

**Planner**:
The model call that writes the Plan.

**Worker**:
The model call that extracts Claims from exactly one source.

**Live Run**:
A run that calls the model provider and records each response with its latency and token counts.

**Replay**:
A run answered entirely from recorded responses. The default.
_Avoid_: mock, cache mode

**Reconciled Value**:
The value accepted for a Line Item after its claims from all sources are compared.

**Formula**:
The arithmetic expression over Line-Item Keys that answers a case's question. Evaluated deterministically, never by a model.

**Perturbation**:
A silent mutation of the Synthetic Ledger that creates a known divergence.
_Avoid_: injection, corruption

**Provisional**:
A result that rests on an unresolved Source Conflict and uses the Filing Excerpt's value until a human decides.

**HITL Review Item**:
A pending request for a human to resolve one Line Item.
_Avoid_: ticket, task

**Gold Label**:
The ground-truth answer, line-item values, Formula and expected Divergence Type for a case. Visible to the evaluator only, never to the Planner or Workers.

**Self-Check**:
The test that a case's gold Formula, applied to its gold values, reproduces the FinanceBench answer.

**Clean Split**:
Cases whose Synthetic Ledger is unperturbed.

**Dirty Split**:
Cases whose Synthetic Ledger carries one Perturbation.

**Citation Grounding Rate**:
The share of claims whose evidence quote is found verbatim in the source and prints the claimed number, on the first attempt and after retry.

**HITL Routing Precision**:
The share of items sent to a human that carry a real Perturbation.

**Baseline**:
A single model call that sees the question and both sources at once, used as the comparison point.

## Error Attribution

A wrong outcome is assigned to the first stage that failed.

**EXTRACTION_ERROR**:
A claim does not match what its own source says.

**RECONCILIATION_ERROR**:
Claims are correct, but the Reconciled Value or Divergence Type is wrong.

**FORMULA_ERROR**:
Reconciled Values are correct, but the Formula or its result is wrong.

## Divergence Types

**CONFIRMED_MATCH**:
Sources agree on a value within tolerance.

**SOURCE_CONFLICT**:
Sources assert contradictory values, or only the primary source lacks the value.

**SILENT_OMISSION**:
A fact in the primary source is absent from an expected secondary source, with no notice.

**SCHEMA_DRIFT**:
The same fact is represented differently: renamed line item, shifted fiscal period or mismatched unit scale.

## Live Run Limits

| Setting | Default |
|---|---|
| `MAX_CONCURRENT_LLM_CALLS` | 3 |
| `LLM_MIN_INTERVAL_SEC` | 4.5 |
| `PLANNER_MODEL` | `google:gemini-3.8-flash` |
| `WORKER_MODEL` | `google:gemini-3.5-flash-lite` |
| Backoff on HTTP 429 and 503 | base 2 s, max delay 60 s, 5 retries, with jitter; `Retry-After` honored |

Rate-limit wait time is logged separately from model latency.
