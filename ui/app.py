"""The results dashboard page and the human review queue.

uv run streamlit run ui/app.py
"""

import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from agentic_truth_reconciler.models import Unit, to_base
from agentic_truth_reconciler.store import Store

ROOT = Path(__file__).resolve().parents[1]
FLAGS = {
    "SOURCE_CONFLICT": ("red", "The sources disagree beyond 0.5%. A person decides."),
    "SILENT_OMISSION": ("orange", "The ledger is missing a line the filing has."),
    "SCHEMA_DRIFT": ("violet", "Same fact under another label, period or unit scale."),
    "CONFIRMED_MATCH": ("green", "The sources agree."),
}


@st.cache_data
def read_page(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def dashboard() -> None:
    path = Path(os.getenv("RECONCILER_DASHBOARD") or ROOT / "docs" / "dashboard.html")
    if not path.is_file():
        st.error("docs/dashboard.html is missing. Build it with `uv run python -m evals.dashboard_page`.")
        return
    components.html(read_page(path), height=1100, scrolling=True)


def store() -> Store:
    return Store(Path(os.getenv("RECONCILER_DB") or ROOT / "data" / "reconciler.db"))


def badge(text: str, colour: str) -> str:
    return f":{colour}-badge[{text}]"


def esc(text) -> str:
    """Model and dataset text is shown as text, never as markdown, badges or math."""
    return re.sub(r"([\\`*_{}\[\]()#+!|<>~$:&])", r"\\\1", str(text))


def normalized(claim) -> str:
    base = to_base(claim.value, claim.unit)
    return f"{base:,} {'' if claim.unit in (Unit.PERCENT, Unit.RATIO, Unit.COUNT) else 'USD'}".strip()


def source_panel(title: str, claim) -> None:
    st.markdown(f"**{title}** · `{claim.source_id}`")
    if claim.value is None:
        st.warning("This source does not report the line.")
        return
    st.markdown(f"{esc(claim.source_label)}: **{claim.value:,} {claim.unit}**")
    st.caption(
        f"Normalized {normalized(claim)} · {claim.fiscal_period} · "
        f"page or section {claim.page_or_section or 'n/a'}"
    )
    st.code(claim.evidence_quote, language=None)


def apply(db: Store, review, value: Decimal, unit: Unit) -> None:
    try:
        result = db.resolve(review.id, value, unit)
    except (KeyError, ValueError) as exc:
        st.error(str(exc))
        return
    answer = "no answer yet" if result.answer is None else f"{result.answer:.4f}"
    st.session_state["done"] = f"Resolved {review.key}. The answer is now {answer}."
    st.rerun()


def review_queue(db: Store) -> None:
    reviews = db.pending_reviews()
    st.metric("Reviews waiting", len(reviews))
    if done := st.session_state.pop("done", None):
        st.success(done)
    if not reviews:
        st.info("No reviews are waiting.")
    for review in reviews:
        result = db.load_result(review.run_id)
        item = next(i for i in result.items if i.key == review.key)
        a, b = item.claims
        colour, meaning = FLAGS[item.divergence]
        with st.container(border=True):
            st.markdown(
                f"### {esc(review.key)} · {esc(review.case_id)}  \n"
                f"{badge(item.divergence, colour)} "
                f"{badge('provisional answer', 'orange') if result.is_provisional else ''}"
            )
            st.caption(meaning)
            left, right = st.columns(2)
            with left:
                source_panel("Source A: SEC filing", a)
            with right:
                source_panel("Source B: internal ledger", b)
            provisional = "none" if review.provisional_value is None else f"{review.provisional_value:,}"
            st.caption(f"The provisional answer uses Source A's value, {provisional} (normalized).")
            approve_a, approve_b, typed, unit, override = st.columns([1, 1, 2, 2, 1])
            if approve_a.button("Approve Source A", key=f"approve-A-{review.id}", disabled=a.value is None):
                apply(db, review, a.value, a.unit)
            if approve_b.button("Approve Source B", key=f"approve-B-{review.id}", disabled=b.value is None):
                apply(db, review, b.value, b.unit)
            text = typed.text_input("Custom value", key=f"custom-{review.id}", placeholder="e.g. 1950")
            units = list(Unit)
            chosen = unit.selectbox("Unit", units, index=units.index(a.unit or Unit.USD_MILLIONS), key=f"unit-{review.id}")
            if override.button("Override", key=f"override-{review.id}"):
                try:
                    value = Decimal(text.strip())
                    if not value.is_finite() or abs(value) >= Decimal(10) ** 20:
                        raise InvalidOperation
                except InvalidOperation:
                    st.error("Enter a plain number, for example 1950.")
                else:
                    apply(db, review, value, chosen)


st.set_page_config(page_title="Agentic Truth Reconciler", layout="wide")
dashboard_tab, queue_tab = st.tabs(["Dashboard", "Review queue"])
with dashboard_tab:
    dashboard()
with queue_tab:
    review_queue(store())
