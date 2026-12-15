"""The results page reads the recorded reports and invents nothing."""

import json
import re
from pathlib import Path

import pytest

from evals import page

REPORTS = Path(__file__).resolve().parents[1] / "evals" / "reports"
REPORT = json.loads((REPORTS / "report.json").read_text(encoding="utf-8"))
RETRIEVAL = json.loads((REPORTS / "retrieval.json").read_text(encoding="utf-8"))
REPORT_MD = (REPORTS / "report.md").read_text(encoding="utf-8")

SMALL_MD = """# Benchmark report

## Read this first

- The second source is a **synthetic** ledger with `planted` errors.
- The ceiling for a perfect run on all 50 is 96%.

## Models used

Recorded 2026-12-15.

The planner and baseline model changed part-way through the run. Read the rows above.

## Retrieval

The table-of-contents method is inspired by STAIR and was developed against these same filings.
"""


def html(report_md=REPORT_MD, report=REPORT, retrieval=RETRIEVAL) -> str:
    return page.build(report, retrieval, report_md)


def test_headline_figures_come_from_the_report():
    shown = html()
    accuracy, base = REPORT["accuracy"], REPORT["baseline"]
    assert f"{accuracy['correct']}/{accuracy['total']}" in shown
    assert f"{base['accuracy']['correct']}/{base['accuracy']['total']}" in shown
    found, single = REPORT["detection"], base["detection"]
    assert f"{found['detected']}/{found['dirty']}" in shown
    assert f"{found['false_alarms']}/{found['clean']}" in shown
    assert f"{single['detected']}/{single['dirty']}" in shown
    assert f"{single['false_alarms']}/{single['clean']}" in shown


def test_cost_is_labelled_pipeline_and_baseline_and_says_retrieval_is_unpriced():
    shown = html()
    pipeline = f"${REPORT['performance']['cost_usd']:.2f}"
    baseline = f"${REPORT['baseline']['cost_usd']:.2f}"
    assert f"{pipeline} pipeline" in shown and f"{baseline} baseline" in shown
    calls = RETRIEVAL["toc_calls"]["recorded"]
    assert f"{calls} table-of-contents retrieval calls are not priced" in shown


def test_caught_errors_and_false_alarms_sit_in_one_tile():
    tile = re.search(r'<article class="tile" id="detection">.*?</article>', html(), re.DOTALL)[0]
    assert "planted errors caught" in tile and "false alarms on clean cases" in tile


def test_every_headline_tile_carries_a_caveat():
    tiles = re.findall(r'<article class="tile".*?</article>', html(), re.DOTALL)
    assert len(tiles) == 4
    assert all('class="caveat"' in tile for tile in tiles)


def test_caveats_are_read_from_the_report_markdown():
    shown = html(SMALL_MD)
    assert "<strong>synthetic</strong>" in shown and "<code>planted</code>" in shown
    assert "changed part-way through the run" in shown
    assert "developed against these same filings" in shown
    assert "ceiling for a perfect run is 96%" in shown


def test_model_change_warning_is_absent_when_the_report_has_none():
    quiet = SMALL_MD.replace("The planner and baseline model changed part-way through the run.", "")
    assert "changed part-way" not in html(quiet)


def test_report_text_is_escaped():
    shown = html(SMALL_MD.replace("planted", "<script>alert(1)</script>"))
    assert "<script>alert" not in shown
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in shown


def test_page_is_self_contained():
    shown = html()
    assert "<script" not in shown
    assert not re.search(r'(src|href)="https?://[^"]*\.(js|css|woff2?)"', shown)
    assert "@import" not in shown and "url(http" not in shown
    assert shown.count("data:font/woff2;base64,") == 4


def test_bars_are_labelled_directly_and_outlined_not_only_coloured():
    chart = re.search(r'<svg[^>]*id="pipeline-vs-baseline".*?</svg>', html(), re.DOTALL)[0]
    assert chart.index("Pipeline") < chart.index("Baseline")
    assert 'fill="#2a6f97"' in chart and 'fill="#c9a227"' in chart
    assert 'stroke="#1b2330"' in chart
    assert "<title" in chart


def test_retrieval_table_lists_every_recorded_method_with_its_caveat_beside_it():
    shown = html()
    for scores in RETRIEVAL["methods"].values():
        assert f"{scores['mrr_at_5']:.3f}" in shown
    section = re.search(r'<section id="retrieval">.*?</section>', shown, re.DOTALL)[0]
    assert "developed against these same filings" in section


def test_each_verdict_is_named_with_its_meaning_not_just_coloured():
    shown = html()
    for name, meaning in page.VERDICTS.items():
        assert f">{name}<" in shown and meaning in shown


def test_the_page_states_what_is_synthetic_and_the_dataset_licence():
    shown = html()
    assert "synthetic" in shown
    assert "CC BY-NC 4.0" in shown and "not affiliated with Patronus AI" in shown


def test_build_is_deterministic():
    assert html() == html()


def test_the_committed_page_is_up_to_date():
    committed = Path(page.OUT)
    if not committed.exists():
        pytest.skip("page not generated yet")
    assert committed.read_text(encoding="utf-8") == html()
