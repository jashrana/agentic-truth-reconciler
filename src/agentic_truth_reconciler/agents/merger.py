"""Join both sources' claims per line item. The filing excerpt's value is kept."""

from ..models import DivergenceType, ExtractedClaimSet, ItemResult, to_base
from .classifier import classify


def reconcile(
    primary: ExtractedClaimSet, secondary: ExtractedClaimSet, keys: list[str]
) -> list[ItemResult]:
    """Each claim set holds exactly one claim per key."""
    first = {claim.key: claim for claim in primary.claims}
    second = {claim.key: claim for claim in secondary.claims}
    items = []
    for key in keys:
        a, b = first[key], second[key]
        divergence = classify(a, b)
        usable = not a.invalid and a.value is not None
        items.append(
            ItemResult(
                key=key,
                divergence=divergence,
                value=to_base(a.value, a.unit) if usable else None,
                requires_hitl=divergence == DivergenceType.SOURCE_CONFLICT,
                claims=[a, b],
            )
        )
    return items
