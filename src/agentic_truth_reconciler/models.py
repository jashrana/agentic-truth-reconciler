"""Data contracts shared by every stage of the pipeline."""

import ast
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator


class Unit(StrEnum):
    USD = "USD"
    USD_THOUSANDS = "USD_THOUSANDS"
    USD_MILLIONS = "USD_MILLIONS"
    USD_BILLIONS = "USD_BILLIONS"
    PERCENT = "PERCENT"
    RATIO = "RATIO"
    COUNT = "COUNT"


class Concept(StrEnum):
    REVENUE = "revenue"
    COGS = "cogs"
    OPERATING_INCOME = "operating_income"
    NET_INCOME = "net_income"
    DEPRECIATION_AMORTIZATION = "depreciation_amortization"
    CAPEX = "capex"
    CASH_FROM_OPERATIONS = "cash_from_operations"
    DIVIDENDS_PAID = "dividends_paid"
    TOTAL_ASSETS = "total_assets"
    TOTAL_CURRENT_ASSETS = "total_current_assets"
    TOTAL_CURRENT_LIABILITIES = "total_current_liabilities"
    NET_PPE = "net_ppe"
    INVENTORY = "inventory"
    ACCOUNTS_RECEIVABLE = "accounts_receivable"
    ACCOUNTS_PAYABLE = "accounts_payable"
    CUSTOM_METRIC = "custom_metric"


class DivergenceType(StrEnum):
    CONFIRMED_MATCH = "CONFIRMED_MATCH"
    SOURCE_CONFLICT = "SOURCE_CONFLICT"
    SILENT_OMISSION = "SILENT_OMISSION"
    SCHEMA_DRIFT = "SCHEMA_DRIFT"


_USD_SCALE = {
    Unit.USD: Decimal(1),
    Unit.USD_THOUSANDS: Decimal(10**3),
    Unit.USD_MILLIONS: Decimal(10**6),
    Unit.USD_BILLIONS: Decimal(10**9),
}


def to_base(value: Decimal, unit: Unit) -> Decimal:
    """Convert a printed value to dollars, or a percent to a ratio."""
    if unit == Unit.PERCENT:
        return value / 100
    return value * _USD_SCALE.get(unit, Decimal(1))


def from_base(value: Decimal, unit: Unit) -> Decimal:
    """Express a formula result in the answer's unit. Only dollar amounts rescale."""
    return value / _USD_SCALE.get(unit, Decimal(1))


class LineItemSpec(BaseModel):
    concept: Concept
    fiscal_period: str = Field(pattern=r"^FY\d{4}(Q[1-4])?$")
    description: str

    @computed_field
    @property
    def key(self) -> str:
        return f"{self.concept}_{self.fiscal_period}"


class Plan(BaseModel):
    items: list[LineItemSpec]
    formula: str = Field(max_length=1000)
    answer_unit: Unit

    @model_validator(mode="after")
    def _formula_matches_items(self) -> "Plan":
        keys = [item.key for item in self.items]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate line-item key")
        try:
            tree = ast.parse(self.formula, mode="eval")
        except SyntaxError as exc:
            raise ValueError(f"formula is not an expression: {exc.msg}") from exc
        except (RecursionError, MemoryError) as exc:
            raise ValueError("formula is too deeply nested to read") from exc
        unplanned = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - set(keys)
        if unplanned:
            raise ValueError(f"formula names unplanned keys: {sorted(unplanned)}")
        return self


class ClaimDraft(BaseModel):
    """What a worker returns for one key. Values are as printed; None means not found."""

    key: str
    value: Decimal | None = Field(max_digits=30)
    unit: Unit | None
    source_label: str | None
    fiscal_period: str | None
    page_or_section: str | None
    evidence_quote: str | None

    @field_validator("evidence_quote")
    @classmethod
    def _restore_whitespace(cls, quote: str | None) -> str | None:
        """Some models double-escape, returning a literal backslash-n for a newline."""
        return quote and quote.replace("\\n", "\n").replace("\\t", "\t")


class Claim(ClaimDraft):
    source_id: str
    invalid: bool = False
    attempts: int = 1


class WorkerOutput(BaseModel):
    claims: list[ClaimDraft]


class ExtractedClaimSet(BaseModel):
    run_id: str
    source_id: str
    claims: list[Claim]


# Ids become file and directory names (.scratch/<run_id>/worker_<source_id>.json).
_FILE_SAFE = r"^[\w.-]+$"


class Source(BaseModel):
    source_id: str = Field(pattern=_FILE_SAFE)
    source_type: Literal["filing_excerpt", "synthetic_ledger"]
    content: str = Field(max_length=200_000)


class Case(BaseModel):
    case_id: str = Field(pattern=_FILE_SAFE)
    company: str
    doc_name: str
    question: str = Field(max_length=4000)
    sources: list[Source]


class ItemResult(BaseModel):
    key: str
    divergence: DivergenceType | None
    value: Decimal | None  # base units
    requires_hitl: bool
    claims: list[Claim]


class CallTelemetry(BaseModel):
    role: Literal["planner", "worker", "baseline", "retriever"]
    model: str
    latency_s: float
    wait_s: float
    input_tokens: int
    output_tokens: int
    source_id: str | None = None  # set on worker calls
    recorded_on: date | None = None  # the day a live call made this recording


class ReconciliationResult(BaseModel):
    run_id: str
    case_id: str
    items: list[ItemResult]
    formula: str = ""
    answer_unit: Unit | None = None  # None when planning failed
    answer: Decimal | None
    is_provisional: bool
    error: str | None = None
    telemetry: list[CallTelemetry] = []


class HITLReviewItem(BaseModel):
    id: int
    run_id: str
    case_id: str
    key: str
    provisional_value: Decimal | None
    status: Literal["pending", "resolved"]
    resolved_value: Decimal | None
