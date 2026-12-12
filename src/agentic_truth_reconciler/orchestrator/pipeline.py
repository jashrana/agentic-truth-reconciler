"""One case end to end: plan, extract each source, reconcile, compute the answer."""

from pathlib import Path

from pydantic_ai.exceptions import UnexpectedModelBehavior

from ..agents.merger import reconcile
from ..formula import FormulaError, solve
from ..models import Case, ReconciliationResult
from . import dispatcher, planner


def compute(result: ReconciliationResult) -> ReconciliationResult:
    """Answer from the item values. A formula that cannot run sets `error` instead of raising."""
    values = {item.key: item.value for item in result.items if item.value is not None}
    try:
        answer, error = solve(result.formula, values, result.answer_unit), None
    except FormulaError as exc:
        answer, error = None, str(exc)
    provisional = any(item.requires_hitl for item in result.items)
    return result.model_copy(
        update={"answer": answer, "error": error, "is_provisional": provisional}
    )


async def run_case(
    case: Case,
    llm,
    models: tuple[str, str],
    run_id: str,
    scratch_root: Path = Path(".scratch"),
) -> ReconciliationResult:
    planner_model, worker_model = models
    result = ReconciliationResult(
        run_id=run_id, case_id=case.case_id, items=[], answer=None, is_provisional=False
    )
    telemetry = []
    try:
        plan, planned = await planner.plan(llm, planner_model, case.question)
        telemetry.append(planned)
        claim_sets, calls = await dispatcher.dispatch(
            llm, worker_model, run_id, case.sources, plan.items, scratch_root
        )
    except UnexpectedModelBehavior as exc:
        # Output that never fits the schema costs this case its answer, not the whole run.
        error = f"model output was unusable: {exc}"
        return result.model_copy(update={"error": error, "telemetry": telemetry})

    claims = {claim_set.source_id: claim_set for claim_set in claim_sets}
    source_ids = {source.source_type: source.source_id for source in case.sources}
    items = reconcile(
        claims[source_ids["filing_excerpt"]],
        claims[source_ids["synthetic_ledger"]],
        [item.key for item in plan.items],
    )
    return compute(
        result.model_copy(
            update={
                "items": items,
                "formula": plan.formula,
                "answer_unit": plan.answer_unit,
                "telemetry": telemetry + calls,
            }
        )
    )
