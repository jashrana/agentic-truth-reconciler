"""The Streamlit app (dashboard page and review queue), driven headless with no model key set."""

import os
import re
import subprocess
import sys
import tomllib
from decimal import Decimal
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from test_pipeline import CONFLICT, changed, margin, row, run

from agentic_truth_reconciler.models import Unit
from agentic_truth_reconciler.store import Store
from evals import page

APP = Path(__file__).resolve().parents[1] / "ui" / "app.py"
DASHBOARD = APP.parents[1] / "docs" / "dashboard.html"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "ui.db"
    monkeypatch.setenv("RECONCILER_DB", str(path))
    monkeypatch.delenv("RECONCILER_DASHBOARD", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("RECONCILER_DEMO", raising=False)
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
    shown = markdown(at)
    assert "Operating income \\| 1854" in shown and "Operating income \\| 1950" in shown
    assert "SOURCE\\_CONFLICT" in shown and "Provisional (waiting for a person)" in shown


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


NOTE = "Replayed example from the recorded run. In the demo, changes reset when the app restarts."


def captions(at) -> list[str]:
    return [c.value for c in at.tabs[1].caption]


def test_a_demo_queue_holds_the_replayed_lockheed_conflict_with_the_recorded_values(db, monkeypatch):
    monkeypatch.setenv("RECONCILER_DEMO", "1")
    at = start()
    assert not at.exception
    (review,) = Store(db).pending_reviews()
    assert (review.case_id, review.key) == ("financebench_id_04412", "revenue_FY2020")
    a, b = next(i for i in Store(db).load_result(review.run_id).items if i.key == review.key).claims
    assert (a.value, b.value) == (Decimal(65398), Decimal(62789))
    assert a.unit == b.unit == Unit.USD_MILLIONS
    assert "65,398" in markdown(at) and "62,789" in markdown(at)
    assert "### revenue\\_FY2020 · financebench\\_id\\_04412" in markdown(at)


def test_the_demo_label_shows_above_the_seeded_review(db, monkeypatch):
    monkeypatch.setenv("RECONCILER_DEMO", "1")
    assert captions(start()).count(NOTE) == 1


@pytest.mark.parametrize("value", [None, "0", "", "true"])
def test_without_the_demo_switch_nothing_is_seeded(db, monkeypatch, value):
    if value is not None:
        monkeypatch.setenv("RECONCILER_DEMO", value)
    at = start()
    assert Store(db).pending_reviews() == []
    assert any("No reviews" in info.value for info in at.tabs[1].info)
    assert NOTE not in captions(at)


def test_the_demo_switch_is_also_read_from_streamlit_secrets(db):
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.secrets["RECONCILER_DEMO"] = "1"
    at.run()
    assert not at.exception
    assert len(Store(db).pending_reviews()) == 1


def test_seeding_twice_makes_one_review(db, monkeypatch):
    monkeypatch.setenv("RECONCILER_DEMO", "1")
    start()
    at = start()
    assert len(Store(db).pending_reviews()) == 1
    assert any(metric.value == "1" for metric in at.tabs[1].metric)


def test_a_resolved_demo_review_is_not_seeded_again(db, monkeypatch):
    monkeypatch.setenv("RECONCILER_DEMO", "1")
    at = start()
    at.button(key="approve-B-1").click().run()
    assert Store(db).pending_reviews() == []
    assert Store(db).load_result("demo_financebench_id_04412").answer is not None
    start()
    assert Store(db).pending_reviews() == []


async def test_a_review_that_is_not_the_demo_has_no_demo_label(tmp_path, db, monkeypatch):
    monkeypatch.setenv("RECONCILER_DEMO", "1")
    Store(db).save_result(await run(tmp_path, ledger=CONFLICT))
    at = start()
    assert len(Store(db).pending_reviews()) == 1
    assert NOTE not in captions(at)


def markdown(at) -> str:
    return " ".join(m.value for m in at.tabs[1].markdown)


def queue_css(at) -> str:
    return next(m.value for m in at.tabs[1].markdown if "<style>" in m.value)


def bordered(block):
    """Bordered containers anywhere below a block."""
    found = []
    for child in getattr(block, "children", {}).values():
        container = getattr(getattr(child, "proto", None), "flex_container", None)
        if container is not None and container.border:
            found.append(child)
        found += bordered(child)
    return found


async def queued_with(tmp_path, db, **on_b):
    """The conflict queued, with fields of Source B's claim replaced after the run."""
    result = await run(tmp_path, ledger=CONFLICT)
    items = [
        item.model_copy(update={"claims": [item.claims[0], item.claims[1].model_copy(update=on_b)]})
        if item.requires_hitl
        else item
        for item in result.items
    ]
    Store(db).save_result(result.model_copy(update={"items": items}))


async def test_verdicts_use_our_colours_not_streamlit_badges(tmp_path, db):
    await queued(tmp_path, db)
    shown = markdown(start())
    text, tint = page._COLOURS["SOURCE_CONFLICT"]
    assert "-badge[" not in shown
    assert f"color:{text};background:{tint};border-color:{text}" in shown and "SOURCE\\_CONFLICT" in shown
    assert f'{page.LABELS["SOURCE_CONFLICT"]} <small class="rq-code">SOURCE\\_CONFLICT</small>' in shown


async def test_provisional_is_the_dashed_ink_span_with_the_hourglass(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    shown = markdown(at)
    assert f'<span class="rq-badge rq-provisional">{page.HOURGLASS}{page.LABELS["provisional"]}</span>' in shown
    css = queue_css(at)
    assert css.count("dashed") == 1 and re.search(r"\.rq-provisional\{[^}]*dashed", css)
    assert page.TOKENS in css


def test_the_queue_takes_colours_from_evals_page_and_copies_no_hex_value():
    source = APP.read_text(encoding="utf-8")
    assert "page.TOKENS" in source and "page._COLOURS" in source and "page.HOURGLASS" in source
    assert not re.search(r"#[0-9a-fA-F]{6}\b", source)


async def test_a_quote_wraps_instead_of_clipping_or_scrolling(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    rule = re.search(r"\.rq-quote\{([^}]*)\}", queue_css(at))[1]
    assert "white-space:pre-wrap" in rule and "overflow-wrap:anywhere" in rule
    assert not at.tabs[1].code


async def test_a_multi_line_quote_stays_one_inline_run_so_markdown_cannot_split_it(tmp_path, db):
    await queued_with(tmp_path, db, evidence_quote="Total net sales\n\n65,398\n---\n1. <b>59,812</b>")
    quotes = re.findall(r'<span class="rq-quote">(.*?)</span>', markdown(start()), re.DOTALL)
    wrapped = next(q for q in quotes if "Total net sales" in q)
    assert "\n" not in wrapped and wrapped.count("<br>") == 3
    assert "<b>" not in wrapped and "\\<b\\>" in wrapped


@pytest.mark.parametrize("unrecorded", [None, "", "null", "n/a", " N/A "])
async def test_an_unrecorded_page_reads_as_not_recorded(tmp_path, db, unrecorded):
    await queued_with(tmp_path, db, page_or_section=unrecorded)
    shown = markdown(start())
    assert "page or section: not recorded" in shown
    assert "n/a" not in shown.lower() and "null" not in shown.lower()


async def test_a_recorded_page_is_shown_as_it_is(tmp_path, db):
    await queued_with(tmp_path, db, page_or_section="Page 66")
    assert "page or section: Page 66" in markdown(start())


async def test_the_two_sources_are_two_bordered_cards_and_the_review_is_not_a_third(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    cards = bordered(at.tabs[1])
    assert len(cards) == 2
    first, second = (" ".join(m.value for m in card.markdown) for card in cards)
    assert first.startswith("**Filing (Source A)**") and second.startswith("**Ledger (Source B)**")
    assert "rq-amount" in first and "rq-amount" in second


async def test_a_source_with_no_value_says_so_and_cannot_be_approved(tmp_path, db):
    Store(db).save_result(await run(tmp_path, filing=changed(income=row("Operating income", None)), ledger=CONFLICT))
    at = start()
    assert "value not recorded" in markdown(at)
    assert at.button(key="approve-A-1").disabled and not at.warning


def test_the_app_imports_when_streamlit_runs_it_with_only_ui_on_the_path(db):
    """AppTest sees pytest's pythonpath; `streamlit run ui/app.py` does not, and evals is not an installed package."""
    root = APP.parents[1]
    done = subprocess.run(
        [sys.executable, "-I", "-c", "import sys; sys.path.insert(0, 'ui'); import app"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", check=False,
        env={**os.environ, "PYTHONPATH": "", "RECONCILER_DB": str(db)},
    )
    assert "ModuleNotFoundError" not in done.stderr, done.stderr[-400:]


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


async def test_the_queue_reads_in_plain_words(tmp_path, db):
    await queued(tmp_path, db)
    at = start()
    text = " ".join([markdown(at), *captions(at), *(b.label for b in at.tabs[1].button)])
    for old in ("PROVISIONAL", "Source A: SEC filing", "Source B: internal ledger", "Normalized", "Approve Source"):
        assert old not in text, old
    assert "Approve the filing (Source A)" in text and "Approve the ledger (Source B)" in text
    assert "uses the value from the filing (Source A)" in text
