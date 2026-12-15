from decimal import Decimal

import pytest
from pydantic import ValidationError

from agentic_truth_reconciler.models import (
    Case,
    Claim,
    ClaimDraft,
    Concept,
    LineItemSpec,
    Plan,
    Source,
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


@pytest.mark.parametrize("bad", ["../x", "a/b", "a\\b", "", "has space"])
def test_ids_that_name_files_cannot_hold_path_characters(bad):
    with pytest.raises(ValidationError):
        Source(source_id=bad, source_type="filing_excerpt", content="x")
    with pytest.raises(ValidationError):
        Case(case_id=bad, company="Acme", doc_name="D", question="q", sources=[])


def test_a_claim_value_with_a_huge_exponent_is_refused():
    fields = dict.fromkeys(("source_label", "fiscal_period", "page_or_section", "evidence_quote"))
    with pytest.raises(ValidationError):
        ClaimDraft(key="k", value=Decimal("1E+9999999"), unit=Unit.USD, **fields)
    assert ClaimDraft(key="k", value=Decimal("1577.5"), unit=Unit.USD, **fields).value == Decimal("1577.5")


def test_a_formula_of_a_thousand_characters_is_not_a_plan():
    long = "revenue_FY2019 " + "+ 1 " * 400
    with pytest.raises(ValidationError):
        Plan.model_validate({"items": [REVENUE], "formula": long, "answer_unit": "RATIO"})
