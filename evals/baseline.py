"""One prompt with the question and both sources, as the comparison point for the pipeline."""

from decimal import Decimal

from pydantic import BaseModel

from agentic_truth_reconciler.models import CallTelemetry, Case, DivergenceType

SYSTEM = f"""Answer a financial question from a filing excerpt, then check a ledger against it.
- answer: the number, in the units and rounding the question asks for, with no symbols. null if the
  sources do not give what is needed. Where the two sources disagree, use the filing excerpt.
- divergences: each kind of disagreement you find between the ledger and the filing, on the line
  items the question needs. Empty if they agree.
  {DivergenceType.SOURCE_CONFLICT}: values differ by more than 0.5%, or only the filing lacks one.
  {DivergenceType.SILENT_OMISSION}: a line in the filing is missing from the ledger.
  {DivergenceType.SCHEMA_DRIFT}: same fact, different line name, fiscal period or unit scale.
  {DivergenceType.CONFIRMED_MATCH}: agreement. It need not be listed."""


class BaselineOutput(BaseModel):
    answer: Decimal | None
    divergences: list[DivergenceType]


async def run_baseline(case: Case, llm, model: str) -> tuple[BaselineOutput, CallTelemetry]:
    content = {source.source_type: source.content for source in case.sources}
    prompt = (
        f"Question: {case.question}\n\n"
        f"Filing excerpt:\n{content['filing_excerpt']}\n\n"
        f"Ledger:\n{content['synthetic_ledger']}"
    )
    return await llm.call("baseline", model, SYSTEM, prompt, BaselineOutput)
