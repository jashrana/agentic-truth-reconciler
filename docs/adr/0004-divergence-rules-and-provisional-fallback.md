# First-match divergence rules with a provisional fallback

Status: accepted (2026-12-12)

Each line item is classified by the first rule that matches. A is the Filing Excerpt, B the Synthetic Ledger; "normalized" means converted to a common unit scale.

| # | Condition | Result |
|---|---|---|
| 1 | A has a value, B has none | `SILENT_OMISSION` |
| 2 | Printed numbers agree but normalized values do not | `SCHEMA_DRIFT` |
| 3 | Normalized values differ by more than 0.5% | `SOURCE_CONFLICT`, `requires_hitl = True` |
| 4 | Values agree but `source_label` or fiscal period differs | `SCHEMA_DRIFT` |
| 5 | Otherwise | `CONFIRMED_MATCH` |

- Labels are compared after normalizing case, whitespace and punctuation. "Total revenue" matches "Total Revenue"; "Total Revenue" against "Net Operating Receipts" is drift.
- Fiscal periods are normalized to `FY2019` or `FY2019Q4` before rule 4.
- If A has no value, the item is `SOURCE_CONFLICT` and goes to HITL.

## Provisional fallback

On `SOURCE_CONFLICT`, the Formula uses A's value, the `ReconciliationResult` is marked `is_provisional = True`, and a pending `HITLReviewItem` is recorded in SQLite. A human resolution in the Streamlit UI overrides the provisional value. Withholding the answer until resolution was rejected: most conflict cases would score no answer in an unattended benchmark.

## Quote verification failures

A claim whose `evidence_quote` fails the substring check is retried once, then counted as `EXTRACTION_ERROR`. It is never treated as a missing value, so it cannot produce a false `SILENT_OMISSION`.

Amended 2026-12-12: the quote must also print the claimed number, so a real line paired with a wrong value fails the same way. Numbers are compared as decimals, ignoring thousands separators and trailing zeros. Sign is not compared, because filings show negatives as parentheses or as words such as "net loss"; a wrong sign surfaces instead as a disagreement with the other source.

## Consequences

- Ledger perturbations cannot change the computed answer, so end-to-end accuracy measures extraction and Formula only. Reconciliation quality is measured by precision, recall and F1 per Divergence Type.
- When A has no value there is nothing to fall back on, so the case has no answer until a human resolves it.
