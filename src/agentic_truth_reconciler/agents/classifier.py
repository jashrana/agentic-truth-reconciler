"""First-match divergence rules (ADR 0004). `a` is the filing excerpt, `b` the ledger."""

import re
from collections.abc import Callable
from decimal import Decimal

from ..models import Claim, DivergenceType, to_base

_TOLERANCE = Decimal("0.005")


def normalize_label(text: str) -> str:
    """Ignore case, whitespace and punctuation."""
    return "".join(char for char in text.casefold() if char.isalnum())


def normalize_period(text: str) -> str:
    """Canonical FY2019 or FY2019Q4. Unrecognized text is only upper-cased."""
    upper = text.strip().upper()
    year = re.search(r"(?<!\d)((?:19|20)\d{2})(?!\d)", upper)
    short = re.search(r"(?:FY|FISCAL)\s*'?(\d{2})(?!\d)", upper)
    if not (year or short):
        return upper
    quarter = re.search(r"Q([1-4])", upper)
    canonical = f"FY{year[1]}" if year else f"FY20{short[1]}"
    return canonical + (f"Q{quarter[1]}" if quarter else "")


def _close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= _TOLERANCE * abs(a)


def _differ(a: str | None, b: str | None, normalize: Callable[[str], str]) -> bool:
    # A field one side did not report is not evidence of drift.
    return a is not None and b is not None and normalize(a) != normalize(b)


def classify(a: Claim, b: Claim) -> DivergenceType | None:
    """Classify one line item, or None if either claim failed verification."""
    if a.invalid or b.invalid:
        return None
    if a.value is None:
        return DivergenceType.SOURCE_CONFLICT
    if b.value is None:
        return DivergenceType.SILENT_OMISSION
    if not _close(to_base(a.value, a.unit), to_base(b.value, b.unit)):
        # Same printed number on a different scale is a unit problem, not a conflict.
        if _close(a.value, b.value):
            return DivergenceType.SCHEMA_DRIFT
        return DivergenceType.SOURCE_CONFLICT
    if _differ(a.source_label, b.source_label, normalize_label) or _differ(
        a.fiscal_period, b.fiscal_period, normalize_period
    ):
        return DivergenceType.SCHEMA_DRIFT
    return DivergenceType.CONFIRMED_MATCH
