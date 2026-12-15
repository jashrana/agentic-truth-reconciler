"""The results dashboard page and the human review queue.

uv run streamlit run ui/app.py
"""

import os
import re
import sqlite3
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from agentic_truth_reconciler.models import Unit, to_base
from agentic_truth_reconciler.store import Store

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # streamlit puts only ui/ on the path, and evals is not an installed package
from evals import page

NOT_RECORDED = {"", "null", "n/a"}
# The queue's look: our tokens, verdict colours only on the verdict spans, one dashed element.
CSS = """
.rq-badge{display:inline-block;border:1px solid;border-radius:4px;padding:1px 8px;font:400 13px var(--sans)}
.rq-code{font:400 11px var(--mono);opacity:.85}
.rq-provisional{border-style:dashed;border-color:var(--ink);color:var(--ink)}
.rq-provisional svg{margin-right:6px}
.rq-amount{font:600 28px var(--serif);font-variant-numeric:tabular-nums}
.rq-unit,.rq-where{color:var(--muted);font-size:14px}
.rq-missing{color:var(--muted);font-size:20px}
.rq-quote{display:block;background:var(--panel);border-radius:4px;padding:8px 12px;margin-top:8px;
font:400 14px var(--mono);white-space:pre-wrap;overflow-wrap:anywhere}
"""
PROVISIONAL = f'<span class="rq-badge rq-provisional">{page.HOURGLASS}{page.LABELS["provisional"]}</span>'
DEMO_RUN = f"demo_{page.TRACE_CASE}"
DEMO_NOTE = "Replayed example from the recorded run. In the demo, changes reset when the app restarts."


def demo_on() -> bool:
    """RECONCILER_DEMO=1 in the environment, or the same key in Streamlit secrets."""
    try:
        value = os.getenv("RECONCILER_DEMO") or st.secrets.get("RECONCILER_DEMO")
    except FileNotFoundError:  # no secrets file: the normal case on a laptop
        return False
    return str(value) == "1"


def seed_demo(db: Store) -> None:
    """Queue the recorded Lockheed conflict once, if this queue has never held a review."""
    if not demo_on() or db.has_held_review():
        return
    _, result = page.replay_result(page.TRACE_CASE, DEMO_RUN)
    try:
        db.save_result(result)
    except sqlite3.IntegrityError:  # another session seeded in the same moment
        pass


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


def badge(kind: str) -> str:
    text, tint = page._COLOURS[kind]
    return (
        f'<span class="rq-badge" style="color:{text};background:{tint};border-color:{text}">'
        f'{esc(page.LABELS[kind])} <small class="rq-code">{esc(kind)}</small></span>'
    )


def recorded(value) -> str | None:
    """The text a source really recorded. None, "", "null" and "n/a" all mean it did not."""
    text = "" if value is None else str(value).strip()
    return None if text.casefold() in NOT_RECORDED else text


def esc(text) -> str:
    """Model and dataset text is shown as text, never as markdown, badges or math."""
    return re.sub(r"([\\`*_{}\[\]()#+!|<>~$:&])", r"\\\1", str(text))


def normalized(claim) -> str:
    base = to_base(claim.value, claim.unit)
    return f"{base:,} {'' if claim.unit in (Unit.PERCENT, Unit.RATIO, Unit.COUNT) else 'USD'}".strip()


def source_card(title: str, claim) -> None:
    where = [
        f"{esc(claim.source_id)} · page or section: {esc(recorded(claim.page_or_section) or 'not recorded')}",
        (
            f"Label: {esc(recorded(claim.source_label) or 'not recorded')} · "
            f"period: {esc(recorded(claim.fiscal_period) or 'not recorded')}"
        ),
    ]
    if claim.value is None:
        amount = '<span class="rq-missing">value not recorded</span>'
    else:
        unit = page._UNITS.get(str(claim.unit), str(claim.unit))
        amount = f'<span class="rq-amount">{claim.value:,}</span> <span class="rq-unit">{esc(unit)}</span>'
        where.append(f"Converted to plain units: {esc(normalized(claim))}")
    # One inline run on one line: a blank line or a leading "1." or "---" in a quote cannot split it.
    lines = [line.strip() for line in (claim.evidence_quote or "").splitlines() if line.strip()]
    quote = (
        f'<span class="rq-quote">{"<br>".join(esc(line) for line in lines)}</span>'
        if lines and recorded(claim.evidence_quote)
        else '<span class="rq-where">No quote recorded.</span>'
    )
    with st.container(border=True):
        st.markdown("\n\n".join([f"**{title}**", amount, f'<span class="rq-where">{"<br>".join(where)}</span>', quote]), unsafe_allow_html=True)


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
    st.markdown(f"<style>{page.TOKENS}{CSS}</style>", unsafe_allow_html=True)
    st.metric("Reviews waiting", len(reviews))
    if done := st.session_state.pop("done", None):
        st.success(done)
    if not reviews:
        st.info("No reviews are waiting.")
    for review in reviews:
        result = db.load_result(review.run_id)
        item = next(i for i in result.items if i.key == review.key)
        a, b = item.claims
        with st.container():
            st.divider()
            if review.run_id == DEMO_RUN:
                st.caption(DEMO_NOTE)
            st.markdown(f"### {esc(review.key)} · {esc(review.case_id)}")
            st.markdown(f"{badge(item.divergence)} {PROVISIONAL if result.is_provisional else ''}", unsafe_allow_html=True)
            st.caption(page.VERDICTS[item.divergence])
            left, right = st.columns(2)
            with left:
                source_card(page.LABELS["source_a"], a)
            with right:
                source_card(page.LABELS["source_b"], b)
            provisional = "none" if review.provisional_value is None else f"{review.provisional_value:,}"
            st.caption(f"The provisional answer uses the value from the filing (Source A): {provisional} (converted to plain units).")
            approve_a, approve_b, typed, unit, override = st.columns([2, 2, 2, 2, 1])
            if approve_a.button("Approve the filing (Source A)", key=f"approve-A-{review.id}", disabled=a.value is None):
                apply(db, review, a.value, a.unit)
            if approve_b.button("Approve the ledger (Source B)", key=f"approve-B-{review.id}", disabled=b.value is None):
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
    queue = store()
    seed_demo(queue)
    review_queue(queue)
