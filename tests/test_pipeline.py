"""End to end with a scripted LLM: pipeline, SQLite store and API."""

import sqlite3
from contextlib import closing
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.exceptions import UnexpectedModelBehavior

from agentic_truth_reconciler.api import create_app
from agentic_truth_reconciler.llm import ReplayMiss
from agentic_truth_reconciler.models import (
    CallTelemetry,
    Case,
    ClaimDraft,
    Concept,
    DivergenceType,
    LineItemSpec,
    Plan,
    Source,
    Unit,
    WorkerOutput,
)
from agentic_truth_reconciler.orchestrator import pipeline
from agentic_truth_reconciler.store import Store

ITEMS = [
    LineItemSpec(concept=Concept.REVENUE, fiscal_period="FY2017", description="Revenue"),
    LineItemSpec(concept=Concept.OPERATING_INCOME, fiscal_period="FY2017", description="Operating income"),
]
REVENUE, INCOME = (item.key for item in ITEMS)
MARGIN = f"{INCOME} / {REVENUE} * 100"


def row(label, value):
    """(label, value) as one source states it; value None means the source lacks the line."""
    return label, value


AGREE = {REVENUE: row("Revenue", "39403"), INCOME: row("Operating income", "1854")}


class FakeLLM:
    """Returns the plan, then claims that quote the rows of whichever source is in the prompt."""

    def __init__(self, filing=AGREE, ledger=AGREE, formula=MARGIN, error=None):
        self.filing, self.ledger, self.formula, self.error = filing, ledger, formula, error

    async def call(self, role, model, system, prompt, output_type):
        if self.error:
            raise self.error
        telemetry = CallTelemetry(
            role=role, model=model, latency_s=0, wait_s=0, input_tokens=1, output_tokens=1
        )
        if output_type is Plan:
            return Plan(items=ITEMS, formula=self.formula, answer_unit=Unit.PERCENT), telemetry
        rows = self.ledger if "LEDGER" in prompt else self.filing
        claims = [
            ClaimDraft(
                key=key,
                value=None if value is None else Decimal(value),
                unit=None if value is None else Unit.USD_MILLIONS,
                source_label=None if value is None else label,
                fiscal_period=None if value is None else "FY2017",
                page_or_section=None,
                evidence_quote=None if value is None else f"{label} | {value}",
            )
            for key, (label, value) in rows.items()
        ]
        return WorkerOutput(claims=claims), telemetry


def content(name, rows):
    return "\n".join([name] + [f"{label} | {value}" for label, value in rows.values() if value])


def make_case(filing=AGREE, ledger=AGREE):
    return Case(
        case_id="c1",
        company="Acme",
        doc_name="D",
        question="What is the FY2017 operating margin?",
        # Ledger listed first: which source is primary must not depend on order.
        sources=[
            Source(source_id="D_LEDGER", source_type="synthetic_ledger", content=content("LEDGER", ledger)),
            Source(source_id="D_FILING", source_type="filing_excerpt", content=content("FILING", filing)),
        ],
    )


async def run(tmp_path, filing=AGREE, ledger=AGREE, run_id="r1", **llm_kwargs):
    llm = FakeLLM(filing, ledger, **llm_kwargs)
    return await pipeline.run_case(make_case(filing, ledger), llm, ("p", "w"), run_id, tmp_path)


def margin(income):
    return Decimal(income) / Decimal(39403) * 100


def changed(**rows):
    return AGREE | {{"revenue": REVENUE, "income": INCOME}[name]: value for name, value in rows.items()}


CONFLICT = changed(income=row("Operating income", "1950"))


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data" / "test.db")


def audit_events(store):
    with closing(sqlite3.connect(store.path)) as db:
        return [event for (event,) in db.execute("SELECT event FROM audit ORDER BY id")]


async def test_agreeing_sources(tmp_path):
    result = await run(tmp_path)
    assert [i.divergence for i in result.items] == [DivergenceType.CONFIRMED_MATCH] * 2
    assert result.answer == margin("1854")
    assert (result.is_provisional, result.error) == (False, None)
    assert [t.role for t in result.telemetry] == ["planner", "worker", "worker"]
    assert len(list((tmp_path / "r1").iterdir())) == 2


async def test_conflict_is_provisional_with_one_review(tmp_path, store):
    result = await run(tmp_path, ledger=CONFLICT)
    store.save_result(result)
    assert result.answer == margin("1854")
    assert result.is_provisional
    [review] = store.pending_reviews()
    assert (review.run_id, review.case_id, review.key, review.status) == ("r1", "c1", INCOME, "pending")
    assert review.provisional_value == Decimal(1854 * 10**6)
    assert store.load_result("r1") == result


@pytest.mark.parametrize(
    ("ledger", "divergence"),
    [
        (changed(income=row("Operating income", None)), DivergenceType.SILENT_OMISSION),
        (changed(income=row("Operating profit", "1854")), DivergenceType.SCHEMA_DRIFT),
    ],
)
async def test_omission_and_drift_need_no_review(tmp_path, store, ledger, divergence):
    result = await run(tmp_path, ledger=ledger)
    store.save_result(result)
    assert result.items[1].divergence == divergence
    assert not result.is_provisional
    assert store.pending_reviews() == []


async def test_resolve_overrides_the_provisional_value(tmp_path, store):
    store.save_result(await run(tmp_path, ledger=CONFLICT))
    [review] = store.pending_reviews()
    result = store.resolve(review.id, Decimal(1950), Unit.USD_MILLIONS)
    assert result.answer == margin("1950")
    assert not result.is_provisional
    assert not result.items[1].requires_hitl
    assert result.items[1].divergence == DivergenceType.SOURCE_CONFLICT
    assert store.pending_reviews() == []
    assert Store(store.path).load_result("r1") == result
    assert audit_events(store) == ["result_saved", "review_resolved"]


async def test_resolve_rejects_second_attempt_and_unknown_id(tmp_path, store):
    store.save_result(await run(tmp_path, ledger=CONFLICT))
    [review] = store.pending_reviews()
    first = store.resolve(review.id, Decimal(1950), Unit.USD_MILLIONS)
    with pytest.raises(ValueError, match="already resolved"):
        store.resolve(review.id, Decimal(1), Unit.USD)
    with pytest.raises(KeyError):
        store.resolve(999, Decimal(1), Unit.USD)
    assert store.load_result("r1") == first


async def test_two_reviews_on_one_run_both_apply(tmp_path, store):
    ledger = {REVENUE: row("Revenue", "41000"), INCOME: row("Operating income", "1950")}
    store.save_result(await run(tmp_path, ledger=ledger))
    for review in store.pending_reviews():
        result = store.resolve(review.id, Decimal(2000), Unit.USD_MILLIONS)
    assert [i.value for i in result.items] == [Decimal(2000 * 10**6)] * 2
    assert result.answer == 100


async def test_primary_without_value_has_no_answer_until_resolved(tmp_path, store):
    result = await run(tmp_path, filing=changed(income=row("Operating income", None)))
    store.save_result(result)
    assert result.answer is None and result.error
    assert result.is_provisional
    [review] = store.pending_reviews()
    assert review.provisional_value is None
    resolved = store.resolve(review.id, Decimal(1854), Unit.USD_MILLIONS)
    assert (resolved.answer, resolved.error, resolved.is_provisional) == (margin("1854"), None, False)


@pytest.mark.parametrize("formula", [f"{REVENUE} / ({INCOME} - {INCOME})", f"{REVENUE} ** 99"])
async def test_formula_that_cannot_compute_sets_error(tmp_path, formula):
    result = await run(tmp_path, formula=formula)
    assert result.answer is None and result.error


async def test_unusable_model_output_fails_only_the_case(tmp_path, store):
    result = await run(tmp_path, error=UnexpectedModelBehavior("bad plan"))
    store.save_result(result)
    assert (result.items, result.answer) == ([], None)
    assert "bad plan" in result.error
    assert store.load_result("r1") == result


async def test_infrastructure_errors_propagate(tmp_path):
    with pytest.raises(ReplayMiss):
        await run(tmp_path, error=ReplayMiss("none"))


def test_unknown_run_and_event_log(store):
    with pytest.raises(KeyError):
        store.load_result("nope")
    store.log("r9", "started", {"case_id": "c1"})
    assert audit_events(store) == ["started"]


async def test_api_review_flow(tmp_path, store):
    store.save_result(await run(tmp_path, ledger=CONFLICT))
    client = TestClient(create_app(store))

    [review] = client.get("/reviews").json()
    assert review["key"] == INCOME
    assert client.get("/results/r1").json()["is_provisional"] is True

    url = f"/reviews/{review['id']}/resolve"
    body = {"value": "1950", "unit": "USD_MILLIONS"}
    resolved = client.post(url, json=body)
    assert resolved.status_code == 200
    assert resolved.json()["is_provisional"] is False
    assert Decimal(resolved.json()["answer"]) == margin("1950")
    assert client.post(url, json=body).status_code == 409
    assert client.post("/reviews/999/resolve", json=body).status_code == 404
    assert client.get("/results/nope").status_code == 404
    assert client.get("/reviews").json() == []


@pytest.mark.parametrize(
    "body",
    [
        {"value": "1", "unit": "EUR"},
        {"value": "Infinity", "unit": "USD"},
        {"value": "1e999999", "unit": "USD"},
        {"unit": "USD"},
    ],
)
def test_api_rejects_bad_resolutions(store, body):
    assert TestClient(create_app(store)).post("/reviews/1/resolve", json=body).status_code == 422
