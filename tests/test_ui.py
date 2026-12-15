"""The Streamlit dashboard, driven headless with no model key set."""

import tomllib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from test_pipeline import CONFLICT, changed, margin, row, run

from agentic_truth_reconciler.store import Store

APP = Path(__file__).resolve().parents[1] / "ui" / "app.py"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "ui.db"
    monkeypatch.setenv("RECONCILER_DB", str(path))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return path


def start() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=60).run()


async def queued(tmp_path, db, ledger=CONFLICT) -> Store:
    store = Store(db)
    store.save_result(await run(tmp_path, ledger=ledger))
    return store


def test_empty_queue_and_charts_load_without_error(db):
    at = start()
    assert not at.exception
    assert any("No reviews" in info.value for info in at.info)
    assert len(at.get("plotly_chart")) >= 4


async def test_review_shows_both_sources_with_their_quotes(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    quotes = [code.value for code in at.code]
    assert "Operating income | 1854" in quotes
    assert "Operating income | 1950" in quotes
    shown = " ".join(markdown.value for markdown in at.markdown)
    assert "SOURCE_CONFLICT" in shown and "provisional" in shown


@pytest.mark.parametrize(("button", "income"), [("A", "1854"), ("B", "1950")])
async def test_approving_a_source_persists_its_value(tmp_path, db, button, income):
    store = await queued(tmp_path, db)
    at = start()
    at.button(key=f"approve-{button}-1").click().run()
    assert not at.exception
    assert store.pending_reviews() == []
    assert store.load_result("r1").answer == margin(income)


async def test_custom_override_persists_the_typed_value(tmp_path, db):
    store = await queued(tmp_path, db)
    at = start()
    at.text_input(key="custom-1").input("2000").run()
    at.button(key="override-1").click().run()
    assert store.load_result("r1").answer == margin("2000")


async def test_nonsense_override_is_refused_and_leaves_the_review_pending(tmp_path, db):
    store = await queued(tmp_path, db)
    at = start()
    at.text_input(key="custom-1").input("a lot").run()
    at.button(key="override-1").click().run()
    assert at.error
    assert len(store.pending_reviews()) == 1


def test_a_recorded_case_replays_and_shows_its_answer(db):
    at = replay("financebench_id_03029")
    assert not at.exception
    assert any("1577" in metric.value for metric in at.metric)


async def test_replaying_a_case_with_an_unverified_claim_shows_it_instead_of_crashing(
    tmp_path, db, monkeypatch
):
    from agentic_truth_reconciler.orchestrator import pipeline

    good = await run(tmp_path)
    broken = good.items[0].model_copy(update={"divergence": None, "value": None})
    bad = good.model_copy(update={"items": [broken, *good.items[1:]], "answer": None, "error": "x"})

    async def fake_run_case(*args, **kwargs):
        return bad

    monkeypatch.setattr(pipeline, "run_case", fake_run_case)
    at = start()
    at.button(key="run-case").click().run()
    assert not at.exception
    assert any("failed verification" in expander.label for expander in at.expander)


def test_dashboard_listens_on_loopback_only():
    config = tomllib.loads((APP.parents[1] / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["address"] == "127.0.0.1"
    assert config["browser"]["gatherUsageStats"] is False


def replay(case_id):
    at = start()
    at.selectbox(key="case").select(case_id).run()
    return at.button(key="run-case").click().run()


def test_replaying_a_case_changes_nothing_until_its_conflicts_are_queued(db):
    at = replay("financebench_id_04412")
    assert Store(db).pending_reviews() == []
    at.button(key="queue-case").click().run()
    assert [r.case_id for r in Store(db).pending_reviews()] == ["financebench_id_04412"]


def test_a_case_already_in_the_queue_cannot_be_queued_twice(db):
    at = replay("financebench_id_04412")
    at.button(key="queue-case").click().run()
    at = replay("financebench_id_04412")
    assert at.button(key="queue-case").disabled
    assert len(Store(db).pending_reviews()) == 1


def test_a_case_with_no_conflict_offers_nothing_to_queue(db):
    at = replay("financebench_id_03029")
    assert not at.exception
    assert not [b for b in at.button if b.key == "queue-case"]


async def test_model_text_is_shown_as_text_not_markdown(tmp_path, db):
    await queued(tmp_path, db, changed(income=row("Operating income :red-badge[x] **b**", "1950")))
    shown = " ".join(markdown.value for markdown in start().markdown)
    assert "\\:red-badge\\[x\\] \\*\\*b\\*\\*" in shown
