"""Planner, worker and dispatcher with a scripted LLM."""

import asyncio
import json
from decimal import Decimal

import pytest

from agentic_truth_reconciler.agents import worker
from agentic_truth_reconciler.models import (
    CallTelemetry,
    ClaimDraft,
    Concept,
    ExtractedClaimSet,
    LineItemSpec,
    Plan,
    Source,
    Unit,
    WorkerOutput,
)
from agentic_truth_reconciler.orchestrator import dispatcher, planner

CONTENT = "[Page 5]\nRevenue\n $\n39,403\nOperating income\n1,854"
ITEMS = [
    LineItemSpec(concept=Concept.REVENUE, fiscal_period="FY2017", description="Total revenue"),
    LineItemSpec(concept=Concept.OPERATING_INCOME, fiscal_period="FY2017", description="Operating income"),
]
REVENUE, INCOME = (item.key for item in ITEMS)


class FakeLLM:
    """Plays back queued outputs, or answers each prompt with a function."""

    def __init__(self, replies):
        self.replies = replies if callable(replies) else list(replies)
        self.calls = []

    async def call(self, role, model, system, prompt, output_type):
        self.calls.append((role, system, prompt, output_type))
        reply = self.replies(prompt) if callable(self.replies) else self.replies.pop(0)
        for _ in range(20):
            await asyncio.sleep(0)
        if isinstance(reply, Exception):
            raise reply
        telemetry = CallTelemetry(
            role=role, model=model, latency_s=0, wait_s=0, input_tokens=1, output_tokens=1
        )
        return reply, telemetry

    @property
    def prompts(self):
        return [prompt for _, _, prompt, _ in self.calls]


def draft(key, value="39403", quote="Revenue $ 39,403", unit=Unit.USD_MILLIONS):
    return ClaimDraft(
        key=key,
        value=None if value is None else Decimal(value),
        unit=unit,
        source_label="Revenue",
        fiscal_period="FY2017",
        page_or_section="Page 5",
        evidence_quote=quote,
    )


def output(*drafts):
    return WorkerOutput(claims=list(drafts))


GOOD_REVENUE = draft(REVENUE)
GOOD_INCOME = draft(INCOME, "1854", "Operating income 1,854")


def source(source_id="FILING"):
    return Source(source_id=source_id, source_type="filing_excerpt", content=CONTENT)


async def extract(*replies):
    llm = FakeLLM(replies)
    claim_set, telemetry = await worker.extract(llm, "m", "run-42", source(), ITEMS)
    return llm, {claim.key: claim for claim in claim_set.claims}, claim_set, telemetry


def test_quote_ok_ignores_whitespace_only():
    assert worker.quote_ok("net  revenue 5", "net\nrevenue 5")
    assert worker.quote_ok("Total net revenue", "Totalnetrevenue")
    assert not worker.quote_ok("net revenue 6", "net\nrevenue 5")
    assert not worker.quote_ok("  ", "net revenue 5")


@pytest.mark.parametrize(
    ("value", "quote"),
    [
        ("1248", "Total 1,248"),
        ("1248", "Total 1248"),
        ("-4625", "Capital expenditures (4,625)"),
        ("-4625", "Capital expenditures $ (4,625)"),
        ("-4625", "Capital expenditures -4625"),
        ("4.6", "$ 4.60"),
        ("4.60", "$ 4.6"),
        ("39403", "Revenue\n $\n39,403\n $\n39,528"),
        ("1854", "January 31,2015\n1,854."),
        ("0.5", "rate of .50%"),
    ],
)
def test_value_in_quote(value, quote):
    assert worker.value_in_quote(Decimal(value), quote)


@pytest.mark.parametrize(
    ("value", "quote"),
    [
        ("1249", "Total 1,248"),
        ("248", "Total 1,248"),
        ("4.6", "$ 4.625"),
        ("1248000000", "Total 1,248"),
        ("5", "no digits here"),
    ],
)
def test_value_not_in_quote(value, quote):
    assert not worker.value_in_quote(Decimal(value), quote)


async def test_real_quote_with_wrong_number_is_rejected():
    wrong = draft(INCOME, "1845", "Operating income 1,854")
    llm, claims, _, _ = await extract(output(GOOD_REVENUE, wrong), output(wrong))
    assert "does not contain the value" in llm.prompts[1]
    assert claims[INCOME].invalid


def test_double_escaped_whitespace_in_a_quote_is_restored():
    # Gemini flash-lite returns a literal backslash-n where the source has a newline.
    assert draft(INCOME, quote="(PP&E)\\n \\t(1,577)").evidence_quote == "(PP&E)\n \t(1,577)"
    assert draft(INCOME, quote=None).evidence_quote is None


async def test_good_claims_need_one_call():
    llm, claims, claim_set, telemetry = await extract(output(GOOD_REVENUE, GOOD_INCOME))
    assert len(llm.calls) == len(telemetry) == 1
    assert (claim_set.run_id, claim_set.source_id) == ("run-42", "FILING")
    assert [c.key for c in claim_set.claims] == [REVENUE, INCOME]
    assert all(not c.invalid and c.attempts == 1 and c.source_id == "FILING" for c in claims.values())


async def test_bad_quote_is_retried_once_for_that_key_then_invalid():
    bad = draft(INCOME, "1855", "Operating income 1,855")
    llm, claims, _, telemetry = await extract(output(GOOD_REVENUE, bad), output(bad))
    assert len(llm.calls) == len(telemetry) == 2
    retry = llm.prompts[1]
    assert INCOME in retry and REVENUE not in retry
    assert (claims[INCOME].invalid, claims[INCOME].attempts) == (True, 2)
    assert (claims[REVENUE].invalid, claims[REVENUE].attempts) == (False, 1)


async def test_claim_that_passes_on_retry():
    bad = draft(INCOME, "1854", "Operating profit 1,854")
    _, claims, _, _ = await extract(output(GOOD_REVENUE, bad), output(GOOD_INCOME))
    assert (claims[INCOME].invalid, claims[INCOME].attempts) == (False, 2)
    assert claims[REVENUE].attempts == 1


@pytest.mark.parametrize("first", [(GOOD_REVENUE,), (GOOD_REVENUE, GOOD_INCOME, GOOD_INCOME)])
async def test_missing_or_duplicated_key_is_retried_then_invalid(first):
    llm, claims, claim_set, _ = await extract(output(*first), output())
    assert len(llm.calls) == 2 and INCOME in llm.prompts[1]
    assert len(claim_set.claims) == 2
    assert (claims[INCOME].invalid, claims[INCOME].attempts) == (True, 2)


async def test_unplanned_key_is_dropped():
    _, _, claim_set, _ = await extract(output(GOOD_REVENUE, GOOD_INCOME, draft("capex_FY2017")))
    assert [c.key for c in claim_set.claims] == [REVENUE, INCOME]


async def test_absent_value_needs_no_quote():
    absent = draft(INCOME, None, None, unit=None)
    llm, claims, _, _ = await extract(output(GOOD_REVENUE, absent))
    assert len(llm.calls) == 1
    assert claims[INCOME].value is None and not claims[INCOME].invalid


async def test_giving_up_on_retry_is_not_an_omission():
    bad = draft(INCOME, "1855", "Operating income 1,855")
    _, claims, _, _ = await extract(output(GOOD_REVENUE, bad), output(draft(INCOME, None, None, None)))
    assert claims[INCOME].invalid


async def test_value_without_unit_is_invalid():
    unitless = draft(INCOME, "1854", "Operating income 1,854", unit=None)
    llm, claims, _, _ = await extract(output(GOOD_REVENUE, unitless), output(unitless))
    assert len(llm.calls) == 2
    assert claims[INCOME].invalid


async def test_worker_prompts_hold_no_question_formula_or_run_id():
    question = "What is the FY2017 operating margin?"
    plan = Plan(items=ITEMS, formula=f"{INCOME} / {REVENUE} * 100", answer_unit=Unit.PERCENT)
    llm = FakeLLM([plan, output(), output()])
    returned, telemetry = await planner.plan(llm, "planner-model", question)
    assert returned == plan and telemetry.role == "planner"
    assert llm.prompts == [question]
    assert all(concept.value in llm.calls[0][1] for concept in Concept)

    await worker.extract(llm, "m", "run-42", source(), returned.items)
    for _, system, prompt, output_type in llm.calls[1:]:
        assert output_type is WorkerOutput
        for leak in (question, plan.formula, "run-42", "FILING"):
            assert leak not in system + prompt
        assert CONTENT in prompt


async def test_dispatch_writes_one_scratch_file_per_source(tmp_path):
    llm = FakeLLM(lambda prompt: output(GOOD_REVENUE, GOOD_INCOME))
    sources = [source("FILING"), source("LEDGER")]
    claim_sets, telemetry = await dispatcher.dispatch(llm, "m", "run-42", sources, ITEMS, tmp_path)
    assert [s.source_id for s in claim_sets] == ["FILING", "LEDGER"]
    assert len(telemetry) == 2
    run_dir = tmp_path / "run-42"
    assert sorted(p.name for p in run_dir.iterdir()) == ["worker_FILING.json", "worker_LEDGER.json"]
    for claim_set in claim_sets:
        path = run_dir / f"worker_{claim_set.source_id}.json"
        saved = json.loads(path.read_text(encoding="utf-8"))
        assert ExtractedClaimSet.model_validate(saved) == claim_set


async def test_dispatch_runs_at_most_five_workers(tmp_path):
    in_flight, peak = 0, 0

    class Counting(FakeLLM):
        async def call(self, *args):
            nonlocal in_flight, peak
            in_flight += 1
            peak = max(peak, in_flight)
            result = await super().call(*args)
            in_flight -= 1
            return result

    llm = Counting(lambda prompt: output(GOOD_REVENUE, GOOD_INCOME))
    sources = [source(f"S{i}") for i in range(8)]
    await dispatcher.dispatch(llm, "m", "r", sources, ITEMS, tmp_path)
    assert peak == 5


async def test_failed_worker_lets_siblings_finish(tmp_path):
    replies = [RuntimeError("quota"), output(GOOD_REVENUE, GOOD_INCOME)]
    llm = FakeLLM(replies)
    with pytest.raises(RuntimeError, match="quota"):
        await dispatcher.dispatch(llm, "m", "r", [source("A"), source("B")], ITEMS, tmp_path)
    assert [p.name for p in (tmp_path / "r").iterdir()] == ["worker_B.json"]
