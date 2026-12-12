from decimal import Decimal

import pytest
from pydantic import ValidationError

from agentic_truth_reconciler.models import (
    Claim,
    Concept,
    LineItemSpec,
    Plan,
    Unit,
    from_base,
    to_base,
)

REVENUE = {"concept": "revenue", "fiscal_period": "FY2019", "description": "x"}


def test_key_is_concept_and_period():
    item = LineItemSpec(concept="capex", fiscal_period="FY2019", description="x")
    assert item.key == "capex_FY2019"


def test_concept_list_is_closed():
    assert len(Concept) == 16
    with pytest.raises(ValidationError):
        LineItemSpec(concept="ebitda", fiscal_period="FY2019", description="x")


@pytest.mark.parametrize("period", ["2019", "FY19", "fy2019", "FY2019Q5", "FY2019 "])
def test_item_rejects_non_canonical_period(period):
    with pytest.raises(ValidationError):
        LineItemSpec(concept="revenue", fiscal_period=period, description="x")


def test_plan_accepts_quarter_and_constants():
    item = {**REVENUE, "fiscal_period": "FY2019Q4"}
    plan = Plan(items=[item], formula="revenue_FY2019Q4 / 365 * 100", answer_unit="PERCENT")
    assert plan.items[0].key == "revenue_FY2019Q4"


@pytest.mark.parametrize(
    "items,formula",
    [
        ([REVENUE], "capex_FY2019"),
        ([REVENUE, REVENUE], "revenue_FY2019"),
        ([REVENUE], "revenue_FY2019 +"),
    ],
    ids=["unplanned name", "duplicate key", "syntax error"],
)
def test_plan_rejects(items, formula):
    with pytest.raises(ValidationError):
        Plan(items=items, formula=formula, answer_unit="RATIO")


def test_unit_conversion():
    assert to_base(Decimal(1577), Unit.USD_MILLIONS) == Decimal(1577000000)
    assert to_base(Decimal(2), Unit.USD_THOUSANDS) == Decimal(2000)
    assert from_base(Decimal(8700000000), Unit.USD_BILLIONS) == Decimal("8.7")
    assert to_base(Decimal(5), Unit.PERCENT) == Decimal("0.05")
    # the formula already yields a percent number, so it is not rescaled
    assert from_base(Decimal("1.9"), Unit.PERCENT) == Decimal("1.9")


def test_claim_requires_source_and_defaults_to_valid():
    fields = {
        "key": "revenue_FY2019",
        "value": None,
        "unit": None,
        "source_label": None,
        "fiscal_period": None,
        "page_or_section": None,
        "evidence_quote": None,
    }
    assert Claim(source_id="s", **fields).invalid is False
    with pytest.raises(ValidationError):
        Claim(**fields)
