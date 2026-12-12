"""The single-prompt comparison point."""

from decimal import Decimal

from agentic_truth_reconciler.models import CallTelemetry, Case, DivergenceType, Source
from evals.baseline import BaselineOutput, run_baseline


async def test_one_call_sees_the_question_and_both_sources():
    seen = []

    class FakeLLM:
        async def call(self, role, model, system, prompt, output_type):
            seen.append((role, model, system, prompt, output_type))
            telemetry = CallTelemetry(
                role=role, model=model, latency_s=1, wait_s=0, input_tokens=1, output_tokens=1
            )
            return BaselineOutput(answer=Decimal(5), divergences=[]), telemetry

    case = Case(
        case_id="c1",
        company="Acme",
        doc_name="D",
        question="What is the margin?",
        sources=[
            Source(source_id="L", source_type="synthetic_ledger", content="LEDGER ROWS"),
            Source(source_id="F", source_type="filing_excerpt", content="FILING TEXT"),
        ],
    )
    output, telemetry = await run_baseline(case, FakeLLM(), "planner-model")

    [(role, model, system, prompt, output_type)] = seen
    assert (role, model, output_type) == ("baseline", "planner-model", BaselineOutput)
    assert output.answer == 5 and telemetry.role == "baseline"
    for needed in ("What is the margin?", "LEDGER ROWS", "FILING TEXT"):
        assert needed in prompt
    assert prompt.index("FILING TEXT") < prompt.index("LEDGER ROWS")
    for kind in DivergenceType:
        assert kind in system
