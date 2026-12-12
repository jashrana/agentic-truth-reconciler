from decimal import Decimal

import pytest

from agentic_truth_reconciler.agents.classifier import (
    classify,
    normalize_label,
    normalize_period,
)
from agentic_truth_reconciler.agents.merger import reconcile
from agentic_truth_reconciler.models import Claim, ExtractedClaimSet

KEY = "revenue_FY2019"


def claim(
    value="100",
    unit="USD_MILLIONS",
    label="Total revenue",
    period="FY2019",
    source="a",
    **extra,
):
    return Claim(
        key=KEY,
        source_id=source,
        value=value,
        unit=unit,
        source_label=label,
        fiscal_period=period,
        page_or_section="1",
        evidence_quote="q",
        **extra,
    )


def absent(source="b"):
    return claim(value=None, unit=None, label=None, period=None, source=source)


@pytest.mark.parametrize(
    "a,b,expected",
    [
        # rule 1: omission
        (claim(), absent(), "SILENT_OMISSION"),
        # rule 2: same printed number, different scale
        (claim(), claim(unit="USD_THOUSANDS"), "SCHEMA_DRIFT"),
        (claim(), claim(unit="USD"), "SCHEMA_DRIFT"),
        # rule 3: contradictory values
        (claim(), claim("105"), "SOURCE_CONFLICT"),
        (claim(), claim("100.6"), "SOURCE_CONFLICT"),
        (claim(), claim("-100"), "SOURCE_CONFLICT"),
        (claim(), claim("105", label="Net sales"), "SOURCE_CONFLICT"),
        # rule 4: renamed line or shifted period
        (claim(), claim(label="Net operating receipts"), "SCHEMA_DRIFT"),
        (claim(), claim(period="FY2018"), "SCHEMA_DRIFT"),
        # rule 5: match
        (claim(), claim(label="TOTAL  Revenue:"), "CONFIRMED_MATCH"),
        (claim(), claim("100.4"), "CONFIRMED_MATCH"),
        (claim(), claim(period="fiscal 2019"), "CONFIRMED_MATCH"),
        (claim(), claim(period=None), "CONFIRMED_MATCH"),
        (claim("1.577", "USD_BILLIONS"), claim("1577"), "CONFIRMED_MATCH"),
        (claim("5", "PERCENT"), claim("0.05", "RATIO"), "CONFIRMED_MATCH"),
        (claim("0"), claim("0"), "CONFIRMED_MATCH"),
        # primary source has nothing to confirm
        (absent("a"), claim(), "SOURCE_CONFLICT"),
        (absent("a"), absent(), "SOURCE_CONFLICT"),
        # a claim that failed verification is not classified
        (claim(invalid=True), claim(), None),
        (claim(), claim(invalid=True), None),
    ],
)
def test_classify(a, b, expected):
    assert classify(a, b) == expected


def test_normalize_label():
    assert normalize_label("Property, plant & equipment - net") == normalize_label(
        "property plant  equipment net"
    )


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("FY2019", "FY2019"),
        ("FY 2019", "FY2019"),
        ("2019", "FY2019"),
        ("fiscal 2019", "FY2019"),
        ("FY19", "FY2019"),
        ("Q4 2019", "FY2019Q4"),
        ("FY2019Q4", "FY2019Q4"),
        ("fiscal year ended January 26, 2019", "FY2019"),
        (" trailing twelve months ", "TRAILING TWELVE MONTHS"),
    ],
)
def test_normalize_period(raw, expected):
    assert normalize_period(raw) == expected


def merged(a, b):
    primary = ExtractedClaimSet(run_id="r", source_id="a", claims=[a])
    secondary = ExtractedClaimSet(run_id="r", source_id="b", claims=[b])
    (item,) = reconcile(primary, secondary, [KEY])
    return item


@pytest.mark.parametrize(
    "b",
    [claim("105", source="b"), absent(), claim(unit="USD_THOUSANDS", source="b")],
    ids=["conflict", "omission", "drift"],
)
def test_reconcile_takes_source_a_value(b):
    item = merged(claim(), b)
    assert item.value == Decimal(100_000_000)
    assert item.requires_hitl is (item.divergence == "SOURCE_CONFLICT")
    assert [c.source_id for c in item.claims] == ["a", "b"]


@pytest.mark.parametrize("a", [absent("a"), claim(invalid=True)], ids=["absent", "invalid"])
def test_reconcile_has_no_value_without_source_a(a):
    assert merged(a, claim(source="b")).value is None


def test_reconcile_orders_by_requested_keys():
    other = claim().model_copy(update={"key": "cogs_FY2019"})
    claims = ExtractedClaimSet(run_id="r", source_id="a", claims=[claim(), other])
    items = reconcile(claims, claims, ["cogs_FY2019", KEY])
    assert [i.key for i in items] == ["cogs_FY2019", KEY]
