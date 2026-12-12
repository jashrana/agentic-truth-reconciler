# Plan first, then extract against fixed keys

Status: accepted (2026-12-12); amended by ADR 0007

Workers are isolated and cannot agree on names, so a planner call reads the question first and emits a `Plan`: the Line-Item Keys and the Formula. Each worker then fills exactly those keys from its own source. The rejected alternative, open extraction with alignment at merge time, blurs reconciliation errors and costs more. The trade-off is that one bad plan fails the whole case, attributed as `FORMULA_ERROR`.

## Contracts

```python
class Unit(StrEnum):
    USD = "USD"
    USD_THOUSANDS = "USD_THOUSANDS"
    USD_MILLIONS = "USD_MILLIONS"
    USD_BILLIONS = "USD_BILLIONS"
    PERCENT = "PERCENT"
    RATIO = "RATIO"
    COUNT = "COUNT"

class LineItemSpec(BaseModel):
    key: str                  # "capex_fy2019"
    description: str
    fiscal_period: str        # "FY2019"

class Plan(BaseModel):
    items: list[LineItemSpec]
    formula: str              # "capex_fy2019 / revenue_fy2019 * 100"

class Claim(BaseModel):
    key: str
    source_id: str
    value: Decimal | None     # as printed, not rescaled; None = not in this source
    unit: Unit | None
    source_label: str | None  # verbatim
    fiscal_period: str | None
    page_or_section: str | None
    evidence_quote: str | None

class ExtractedClaimSet(BaseModel):
    run_id: str
    source_id: str
    claims: list[Claim]       # exactly one per planned key
```

## Invariants

- A worker receives only its assigned source and `Plan.items`: never the question, `Plan.formula` or sibling scratch files.
- Code verifies that `evidence_quote` is a substring of the source text after whitespace normalization.
