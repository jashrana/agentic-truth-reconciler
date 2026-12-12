# Source B is a controlled synthetic ledger

Status: accepted (2026-12-12)

Agentic Truth Reconciler is a portfolio and live-demo project, so reproducibility, offline CI and defensible metrics matter more than source independence. Source B is therefore a synthetic ledger of line items (`label`, `value`, `unit`, `fiscal_period`, `source_doc_id`) derived from FinanceBench evidence, built once, reviewed by hand and committed.

## Considered options

- **Real XBRL from SEC EDGAR `companyfacts`**: truly independent, but needs company-to-CIK and tag mapping, lacks direct tags for derived metrics, and ties the benchmark to a rate-limited live API.
- **Original `prepare_financebench.py` design**: rejected. Source B carried the question and the ground-truth answer, and the perturbations named their own labels.

## Anti-leakage rules

- The ledger contains no question text, no answers field and no hint strings.
- Perturbations are silent and realistic:
  - `SOURCE_CONFLICT`: shift a numeric value by 3-7%.
  - `SILENT_OMISSION`: delete the row.
  - `SCHEMA_DRIFT`: rename the label to a GAAP/non-GAAP synonym, or change `USD_MILLIONS` to `USD_THOUSANDS` without rescaling the value.
- Ground-truth answers and `expected_divergence` live in `evals/dataset/gold_labels.json`, which workers never read.

## Consequences

- Clean-split matches are not independent corroboration; the benchmark measures reconciliation logic, not source reliability. `CONTEXT.md` and every benchmark report must say so.
- `scripts/prepare_financebench.py` must be rewritten to meet the rules above.
