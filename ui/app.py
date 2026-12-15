"""Review queue, case replay and benchmark charts.

uv run streamlit run ui/app.py
"""

import asyncio
import json
import os
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st

from agentic_truth_reconciler import charts
from agentic_truth_reconciler.llm import LLM, ReplayMiss, load_models
from agentic_truth_reconciler.models import Case, Unit, to_base
from agentic_truth_reconciler.orchestrator.pipeline import run_case
from agentic_truth_reconciler.store import Store

ROOT = Path(__file__).resolve().parents[1]
DATASET, REPORTS = ROOT / "evals" / "dataset", ROOT / "evals" / "reports"
FLAGS = {
    "SOURCE_CONFLICT": ("red", "The sources disagree beyond 0.5%. A person decides."),
    "SILENT_OMISSION": ("orange", "The ledger is missing a line the filing has."),
    "SCHEMA_DRIFT": ("violet", "Same fact under another label, period or unit scale."),
    "CONFIRMED_MATCH": ("green", "The sources agree."),
}


UNVERIFIED = ("gray", "A claim failed verification, so this line has no verdict.")


@st.cache_data
def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data
def benchmark_cases() -> dict[str, Case]:
    cases = [Case.model_validate(c) for split in ("clean", "dirty") for c in read_json(DATASET / f"{split}_split.json")]
    return {case.case_id: case for case in sorted(cases, key=lambda case: case.case_id)}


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
        st.info("No reviews are waiting. Replay a case with a conflict in the next tab.")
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


def show_result(case: Case, result) -> None:
    gold = read_json(DATASET / "gold_labels.json")[case.case_id]
    st.markdown(esc(case.question))
    answer = "none" if result.answer is None else f"{result.answer:.4f}"
    left, right = st.columns(2)
    left.metric("Answer", answer)
    right.metric("FinanceBench answer", gold["answer"])
    if result.is_provisional:
        st.markdown(badge("provisional: a review is waiting", "orange"))
    if result.error:
        st.error(esc(result.error))
    st.markdown("Plan")
    st.code(f"{result.formula}   [{result.answer_unit}]", language=None)
    for item in result.items:
        colour, _ = FLAGS.get(item.divergence, UNVERIFIED)
        label = item.divergence or "failed verification"
        with st.expander(f"{item.key}: {label}", expanded=item.requires_hitl):
            st.markdown(badge(label, colour))
            left, right = st.columns(2)
            with left:
                source_panel("Source A: SEC filing", item.claims[0])
            with right:
                source_panel("Source B: internal ledger", item.claims[1])


def case_replay(db: Store) -> None:
    cases = benchmark_cases()
    choice = st.selectbox("Benchmark case", list(cases), key="case")
    st.caption("Replays the recorded model calls: no key and no cost. Nothing is saved until you queue it.")
    if st.button("Replay this case", key="run-case"):
        case = cases[choice]
        run_id = f"{datetime.now():%Y%m%dT%H%M%S%f}_{case.case_id}"
        try:
            result = asyncio.run(run_case(case, LLM("replay", ROOT / "evals" / "recorded_responses"), load_models(), run_id, ROOT / ".scratch"))
        except ReplayMiss as exc:
            st.error(f"{exc}. Record this case first with evals.run --live.")
            return
        st.session_state["replayed"] = (case, result)
    if "replayed" not in st.session_state:
        return
    case, result = st.session_state["replayed"]
    show_result(case, result)
    if not any(item.requires_hitl for item in result.items):
        return
    queued = any(review.case_id == case.case_id for review in db.pending_reviews())
    if st.button("Queue its conflicts for review", key="queue-case", disabled=queued):
        db.save_result(result)
        st.session_state["done"] = f"Queued {case.case_id}. Open the Review queue tab."
        st.rerun()
    if queued:
        st.caption("This case already has a review waiting.")


def benchmark() -> None:
    report, retrieval = read_json(REPORTS / "report.json"), read_json(REPORTS / "retrieval.json")
    left, right = st.columns(2)
    left.metric("Pipeline accuracy", f"{report['accuracy']['correct']}/{report['accuracy']['total']}")
    right.metric("Baseline accuracy", f"{report['baseline']['accuracy']['correct']}/{report['baseline']['accuracy']['total']}")
    if any(len(found) > 1 for role, found in report.get("models", {}).items() if role != "worker"):
        st.warning("The planner and baseline model changed part-way through the run. See the full report below.")
    for figure in (charts.pipeline_vs_baseline(report), charts.retrieval(retrieval), charts.attribution(report), charts.f1_by_type(report)):
        st.plotly_chart(figure, width="stretch")
    with st.expander("Full report"):
        st.markdown((REPORTS / "report.md").read_text(encoding="utf-8"))


st.set_page_config(page_title="Agentic Truth Reconciler", layout="wide")
st.title("Agentic Truth Reconciler")
database = store()
queue_tab, case_tab, benchmark_tab = st.tabs(["Review queue", "Replay a case", "Benchmark and retrieval"])
with queue_tab:
    review_queue(database)
with case_tab:
    case_replay(database)
with benchmark_tab:
    benchmark()
