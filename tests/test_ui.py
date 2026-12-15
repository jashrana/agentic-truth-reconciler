"""The Streamlit app (dashboard page and review queue), driven headless with no model key set."""

import tomllib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from test_pipeline import CONFLICT, changed, margin, row, run

from agentic_truth_reconciler.store import Store

APP = Path(__file__).resolve().parents[1] / "ui" / "app.py"
DASHBOARD = APP.parents[1] / "docs" / "dashboard.html"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "ui.db"
    monkeypatch.setenv("RECONCILER_DB", str(path))
    monkeypatch.delenv("RECONCILER_DASHBOARD", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return path


def start() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=60).run()


async def queued(tmp_path, db, ledger=CONFLICT) -> Store:
    store = Store(db)
    store.save_result(await run(tmp_path, ledger=ledger))
    return store


def test_the_app_has_exactly_two_tabs(db):
    at = start()
    assert not at.exception
    assert [tab.label for tab in at.tabs] == ["Dashboard", "Review queue"]


def test_the_dashboard_tab_renders_the_dashboard_page(db):
    at = start()
    frames = at.tabs[0].get("iframe")
    assert len(frames) == 1
    assert frames[0].proto.srcdoc == DASHBOARD.read_text(encoding="utf-8")
    assert frames[0].proto.scrolling


def test_a_missing_dashboard_file_is_a_clear_error_and_the_queue_still_works(db, tmp_path, monkeypatch):
    monkeypatch.setenv("RECONCILER_DASHBOARD", str(tmp_path / "dashboard.html"))
    at = start()
    assert not at.exception
    message = " ".join(error.value for error in at.tabs[0].error)
    assert "docs/dashboard.html" in message and "uv run python -m evals.dashboard_page" in message
    assert not at.get("iframe")
    assert any("No reviews" in info.value for info in at.tabs[1].info)


def test_the_empty_queue_says_so(db):
    at = start()
    assert any("No reviews" in info.value for info in at.tabs[1].info)
    assert not any("next tab" in info.value for info in at.info)


async def test_review_shows_both_sources_with_their_quotes(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    quotes = [code.value for code in at.tabs[1].code]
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


async def test_a_unit_that_does_not_fit_the_line_is_refused_with_its_error(tmp_path, db):
    store = await queued(tmp_path, db)
    at = start()
    at.text_input(key="custom-1").input("5").run()
    at.selectbox(key="unit-1").select("PERCENT").run()
    at.button(key="override-1").click().run()
    assert not at.exception
    assert any("does not match this item's unit" in error.value for error in at.tabs[1].error)
    assert len(store.pending_reviews()) == 1


async def test_resolving_a_pending_review_empties_the_queue_and_says_so(tmp_path, db):
    store = await queued(tmp_path, db)
    at = start()
    assert any(metric.value == "1" for metric in at.tabs[1].metric)
    at.button(key="approve-A-1").click().run()
    assert not at.exception
    assert any("Resolved" in success.value for success in at.tabs[1].success)
    assert store.pending_reviews() == []


def test_the_app_config_hides_streamlit_chrome():
    config = tomllib.loads((APP.parents[1] / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["client"]["toolbarMode"] == "minimal"


def test_dashboard_listens_on_loopback_only():
    config = tomllib.loads((APP.parents[1] / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["address"] == "127.0.0.1"
    assert config["browser"]["gatherUsageStats"] is False


async def test_model_text_is_shown_as_text_not_markdown(tmp_path, db):
    await queued(tmp_path, db, changed(income=row("Operating income :red-badge[x] **b**", "1950")))
    shown = " ".join(markdown.value for markdown in start().markdown)
    assert "\\:red-badge\\[x\\] \\*\\*b\\*\\*" in shown
