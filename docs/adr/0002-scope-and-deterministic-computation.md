# Reconcile line items, compute answers deterministically

Status: accepted (2026-12-12)

The benchmark covers the 50 `metrics-generated` FinanceBench cases, all with numeric answers, most of which appear to be derived rather than quoted. The pipeline therefore extracts and reconciles the input line items across sources, then evaluates an arithmetic Formula over Line-Item Keys with a safe, deterministic Python evaluator. The Formula is written before extraction (see ADR 0003). The model never does arithmetic.

## Considered options

- **Line items only, no computed answer**: loses end-to-end accuracy against FinanceBench ground truth.
- **Direct-lookup questions only** (about 8 by a rough string check): too few for per-type precision and recall.
- **All 150 questions**: prose answers need an LLM judge, which is nondeterministic and has no match tolerance.

## Evaluation

- 25 cases in `clean_split`, 25 in `dirty_split`, the latter balanced across `SOURCE_CONFLICT`, `SILENT_OMISSION` and `SCHEMA_DRIFT` (9/8/8).
- Report end-to-end numeric accuracy and attribute each failure to `EXTRACTION_ERROR`, `RECONCILIATION_ERROR` or `FORMULA_ERROR`.
- Gold answers and perturbation labels live only in `gold_labels.json` (see ADR 0001).

## Consequences

- Error attribution needs gold line-item values per case, not just the final answer, so `gold_labels.json` must hold them and they need hand review.
- A perturbation must hit a line item that the Formula uses.
