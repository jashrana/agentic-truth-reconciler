"""One worker reads one source and fills the planned keys, with one retry for bad claims."""

import re
from decimal import Decimal

from ..models import (
    Claim,
    ClaimDraft,
    ExtractedClaimSet,
    LineItemSpec,
    Source,
    Unit,
    WorkerOutput,
)

# Prompts carry no IDs or timestamps: replay keys are hashes of the prompt.
SYSTEM = f"""You extract line items from one source document. Return exactly one claim per requested key.
- value: the number exactly as printed, without currency symbols or thousands separators, negative
  if printed in parentheses. Do not rescale, convert or compute.
- unit: the scale the source states for that number, one of {", ".join(Unit)}.
- source_label: the line's label exactly as the source names it.
- fiscal_period: the period the source gives for that number, as FY2019 or FY2019Q4. A column headed
  by a period-end date belongs to the year of that date.
- page_or_section: the [Page N] marker above the line, or null if the source has none.
- evidence_quote: one contiguous passage copied character for character from the source that
  contains the number.
The source may name a line differently from the description: match by meaning. If the source does
not report a key, set value and every other field except key to null. Never guess or derive a value."""


# A printed number: optional thousands separators and decimals.
_NUMBER = re.compile(r"(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?|\.\d+")


def quote_ok(quote: str, content: str) -> bool:
    """True if the quote appears in the content, ignoring whitespace."""
    needle = "".join(quote.split())
    return bool(needle) and needle in "".join(content.split())


def value_in_quote(value: Decimal, quote: str) -> bool:
    """True if the quote prints this number. Sign is not checked: (4,625) and a stated loss both count."""
    return any(Decimal(n.replace(",", "")) == abs(value) for n in _NUMBER.findall(quote))


def _prompt(source: Source, items: list[LineItemSpec]) -> str:
    keys = "\n".join(f"- {i.key} | {i.fiscal_period} | {i.description}" for i in items)
    return f"Line items (key | fiscal period | description):\n{keys}\n\nSource:\n{source.content}"


def _problem(drafts: list[ClaimDraft], content: str) -> str | None:
    """Why the drafts for one key cannot be accepted, or None."""
    if len(drafts) != 1:
        return f"expected exactly one claim, got {len(drafts)}"
    claim = drafts[0]
    if claim.value is None:
        return None
    if claim.unit is None:
        return "value has no unit"
    if not quote_ok(claim.evidence_quote or "", content):
        return "evidence_quote is not copied from the source"
    if not value_in_quote(claim.value, claim.evidence_quote):
        return "evidence_quote does not contain the value"
    return None


def _by_key(output: WorkerOutput, key: str) -> list[ClaimDraft]:
    return [claim for claim in output.claims if claim.key == key]


async def extract(llm, model, run_id, source: Source, items: list[LineItemSpec]):
    """Return the source's claims, one per item in order, and the telemetry of each call."""
    output, telemetry = await llm.call("worker", model, SYSTEM, _prompt(source, items), WorkerOutput)
    calls = [telemetry.model_copy(update={"source_id": source.source_id})]
    drafts = {item.key: _by_key(output, item.key) for item in items}
    problems = {key: _problem(found, source.content) for key, found in drafts.items()}
    failed = [item for item in items if problems[item.key]]

    if failed:
        reasons = "\n".join(f"- {item.key}: {problems[item.key]}" for item in failed)
        prompt = f"{_prompt(source, failed)}\n\nYour previous answer was rejected:\n{reasons}"
        output, telemetry = await llm.call("worker", model, SYSTEM, prompt, WorkerOutput)
        calls.append(telemetry.model_copy(update={"source_id": source.source_id}))

    claims = []
    for item in items:
        found = drafts[item.key]
        retried = bool(problems[item.key])
        invalid = False
        if retried:
            again = _by_key(output, item.key)
            invalid = _problem(again, source.content) is not None
            # Dropping a value it first reported is not evidence the source omits it.
            if not invalid and again[0].value is None and any(c.value is not None for c in found):
                invalid = True
            else:
                found = again or found
        blank = dict.fromkeys(ClaimDraft.model_fields) | {"key": item.key}
        claim = found[0].model_dump() if found else blank
        claims.append(
            Claim(**claim, source_id=source.source_id, invalid=invalid, attempts=1 + retried)
        )
    return ExtractedClaimSet(run_id=run_id, source_id=source.source_id, claims=claims), calls
