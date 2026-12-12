"""Turn a question into the line items to read and the formula over them."""

from ..models import CallTelemetry, Concept, Plan, Unit

SYSTEM = f"""You plan how to answer a financial question from company filings. Do not answer it.
Return the line items to read and the formula that computes the answer from them.
- items: one per distinct (concept, fiscal_period). concept is one of: {", ".join(Concept)}.
  Use custom_metric only when no other concept fits.
- fiscal_period: FY2019, or FY2019Q4 for a quarter.
- description: the line as a filing would name it, specific enough to find it, with no values.
- formula: arithmetic over item keys with + - * / ** and numbers only, no functions. A key is
  <concept>_<fiscal_period>, for example capex_FY2019. capex and dividends_paid are used as
  positive amounts.
- answer_unit: the unit the question asks for, one of {", ".join(Unit)}. A PERCENT answer needs
  * 100 in the formula. Dollar values are already converted to whole dollars and the result is
  converted to answer_unit for you, so never add scaling factors."""


async def plan(llm, model: str, question: str) -> tuple[Plan, CallTelemetry]:
    return await llm.call("planner", model, SYSTEM, question, Plan)
