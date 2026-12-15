"""The results page reads the recorded reports and invents nothing."""

import copy
import itertools
import json
import re
from pathlib import Path

import pytest

from evals import page

REPORTS = Path(__file__).resolve().parents[1] / "evals" / "reports"
REPORT = json.loads((REPORTS / "report.json").read_text(encoding="utf-8"))
RETRIEVAL = json.loads((REPORTS / "retrieval.json").read_text(encoding="utf-8"))
REPORT_MD = (REPORTS / "report.md").read_text(encoding="utf-8")

TRACE = {
    "case_id": "case_1",
    "key": "revenue_FY2020",
    "a": {"source_id": "ACME_10K_FILING", "value": "65398", "unit": "USD_MILLIONS", "page": "Page 66",
          "quote": "Total net sales\n65,398"},
    "b": {"source_id": "ACME_10K_LEDGER", "value": "62789", "unit": "USD_MILLIONS", "page": None,
          "quote": "Total net sales | 62789"},
    "answer": "1.3314",
    "reference": "1.33",
    "question": "What is Acme's FY2020 asset turnover ratio? Round to two decimal places.",
    "formula": "revenue_FY2020 / total_assets_FY2020",
}


def section(shown: str, name: str) -> str:
    return re.search(rf'<section id="{name}">.*?</section>', shown, re.DOTALL)[0]


def html(report=REPORT, retrieval=RETRIEVAL, trace=TRACE) -> str:
    return page.build(report, retrieval, trace)


def only_one_model(report: dict) -> dict:
    """The same report, as if every case had used one planner model and one baseline model."""
    single = copy.deepcopy(report)
    for role in ("planner", "baseline"):
        groups = single["models"][role]
        keep = max(groups, key=lambda model: len(groups[model]["cases"]))
        single["models"][role] = {keep: groups[keep]}
    return single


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


def tile_of(shown: str, name: str) -> str:
    return re.search(rf'<article class="tile" id="{name}">.*?</article>', shown, re.DOTALL)[0]


def figures(tile: str) -> list[str]:
    return re.findall(r'<p class="figure">(.*?)</p>', tile)


def test_the_accuracy_tile_gives_both_comparisons_at_equal_weight():
    big = max(REPORT["models"]["planner"].values(), key=lambda group: len(group["cases"]))
    baseline = max(REPORT["models"]["baseline"].values(), key=lambda group: len(group["cases"]))
    tile = tile_of(html(), "accuracy")
    n = len(big["cases"])
    accuracy = REPORT["accuracy"]
    assert figures(tile) == [f"{accuracy['correct']}/{accuracy['total']}", f"{big['correct']}/{n}"]
    assert f"{baseline['correct']}/{n}" in tile and f"All {accuracy['total']} cases" in tile
    assert f"The {n} same-model cases" in tile


def test_the_accuracy_tile_has_one_figure_for_a_single_model_run():
    tile = tile_of(html(only_one_model(REPORT)), "accuracy")
    assert len(figures(tile)) == 1 and "same-model" not in tile


def test_cost_is_two_labelled_figures_and_says_retrieval_is_unpriced():
    tile = tile_of(html(), "cost")
    ours, theirs = REPORT["performance"]["cost_usd"], REPORT["baseline"]["cost_usd"]
    assert figures(tile) == [f"${ours:.2f}", f"${theirs:.2f}"]
    assert tile.index(">Pipeline<") < tile.index(">Single-prompt baseline<")
    assert tile.count(f"${ours:.2f}") == 1
    assert f"Excludes {RETRIEVAL['toc_calls']['recorded']} table-of-contents retrieval calls" in tile


def test_caught_errors_and_false_alarms_sit_in_one_tile():
    tile = re.search(r'<article class="tile" id="detection">.*?</article>', html(), re.DOTALL)[0]
    assert "planted errors caught" in tile and "false alarms on clean cases" in tile


def test_every_headline_tile_carries_one_caveat():
    tiles = re.findall(r'<article class="tile".*?</article>', html(), re.DOTALL)
    assert len(tiles) == 4
    assert all(tile.count('class="caveat"') == 1 for tile in tiles)


def test_every_caveat_is_stated_exactly_once():
    shown = html()
    notes = page.caveats(REPORT, RETRIEVAL)
    assert len(notes) >= 8
    for name, text in notes.items():
        assert shown.count(page._e(text)) == 1, name


def test_the_page_wide_caveats_come_before_any_number():
    shown = html()
    assert shown.index(page._e(page.caveats(REPORT, RETRIEVAL)["synthetic"])) < shown.index('class="tiles"')


def test_the_model_caveat_and_split_line_vanish_for_a_single_model_run():
    shown = html(only_one_model(REPORT))
    assert "different model" not in shown and "same-model" not in shown


def test_every_caveat_in_the_report_is_covered_by_the_page():
    notes = page.caveats(REPORT, RETRIEVAL)
    first = REPORT_MD.split("## Read this first")[1].split("\n## ")[0]
    bullets = [line for line in first.splitlines() if line.startswith("- ")]
    assert bullets
    for bullet in bullets:
        covered = [ids for phrase, ids in page.COVERS.items() if phrase in bullet]
        assert covered, f"the page does not cover: {bullet}"
        assert all(name in notes for ids in covered for name in ids)
    assert "changed part-way" in REPORT_MD and "models" in notes
    assert "developed against these same filings" in REPORT_MD and "stair" in notes


def test_report_and_page_agree_on_the_unscorable_cases():
    assert "Two cases cannot be scored" in REPORT_MD
    assert f"is {100 - 100 * page.UNSCORABLE // REPORT['cases']}%" in REPORT_MD
    for case in re.findall(r"financebench_id_\d+", page.caveats(REPORT, RETRIEVAL)["unscorable"]):
        assert case in REPORT_MD


def test_text_from_the_trace_is_escaped():
    trace = copy.deepcopy(TRACE)
    trace["a"]["quote"] = "<script>alert(1)</script>"
    shown = html(trace=trace)
    assert "<script>alert" not in shown and "&lt;script&gt;alert(1)&lt;/script&gt;" in shown


def test_page_is_self_contained():
    shown = html()
    assert "<script" not in shown
    assert not re.search(r'(src|href)="https?://[^"]*\.(js|css|woff2?)"', shown)
    assert "@import" not in shown and "url(http" not in shown
    assert not re.search(r'<link[^>]*href="https?:', shown)
    assert shown.count("data:font/woff2;base64,") == 4


def test_the_head_describes_the_page_and_avoids_a_favicon_request():
    head = re.search(r"<head>.*?</head>", html(), re.DOTALL)[0]
    assert re.search(r'<meta name="description" content="[^"]{40,}"', head)
    assert '<meta name="color-scheme" content="light">' in head
    assert '<link rel="icon" href="data:,">' in head


def test_bars_are_html_rows_labelled_directly_and_outlined():
    chart = re.search(r'<figure id="pipeline-vs-baseline".*?</figure>', html(), re.DOTALL)[0]
    assert "<svg" not in chart
    assert chart.index(">Pipeline<") < chart.index(">Baseline<")
    assert "background:#2a6f97" in chart and "background:#c9a227" in chart
    assert f"{100 * REPORT['accuracy']['correct'] / REPORT['accuracy']['total']:.1f}%" in chart


def test_each_bar_value_sits_inside_its_track_right_after_the_bar():
    chart = re.search(r'<figure id="pipeline-vs-baseline".*?</figure>', html(), re.DOTALL)[0]
    rows = re.findall(r'<div class="bar-row">.*?</div>', chart, re.DOTALL)
    assert len(rows) == 6
    for row in rows:
        assert re.search(
            r'<span class="track"><span class="fill"[^>]*></span><span class="val">[^<]+</span></span></div>$', row
        )


def test_the_flat_tiles_have_no_fill_shadow_or_box():
    rule = re.search(r"\.tile\{[^}]*\}", page._STYLE)[0]
    assert "background" not in rule and "box-shadow" not in rule and "border:" not in rule


def test_tables_stack_as_labelled_cards_on_a_phone_and_never_need_sideways_scrolling():
    shown = html()
    assert 'class="scroll"' not in shown and 'class="hint"' not in shown
    tables = re.findall(r"<table>.*?</table>", shown, re.DOTALL)
    assert len(tables) == 3
    for table in tables:
        assert re.search(r'<caption class="sr">[^<]+</caption>', table)
        cells = re.findall(r"<td[ >]", table)
        assert cells and len(re.findall(r'<td[^>]*data-label="[^"]+"', table)) == len(cells)
    phone = re.search(r"@media\(max-width:600px\)\{.*?\}\}\n", page._STYLE, re.DOTALL)[0]
    assert "attr(data-label)" in phone and "display:block" in phone


def test_tables_are_capped_on_a_wide_screen():
    assert re.search(r"table\{[^}]*max-width:\d+px", page._STYLE)


def retrieval(shown: str | None = None) -> str:
    return section(shown or html(), "retrieval")


def test_retrieval_is_ranked_by_mrr_and_the_toc_row_is_an_upper_bound():
    rows = re.findall(r'<tr><th scope="row">.*?</tr>', retrieval(), re.DOTALL)
    scores = [float(re.search(r'class="value">([\d.]+)<', row)[1]) for row in rows]
    assert scores == sorted(scores, reverse=True)
    assert len(scores) == len([m for m in RETRIEVAL["methods"].values() if m])
    assert "upper bound" in rows[0] and "table-of-contents" in rows[0]
    assert retrieval().count("upper bound") == 1


def test_retrieval_bars_are_neutral_so_steel_and_ochre_stay_the_pipeline_pair():
    section_html = retrieval()
    assert "#2a6f97" not in section_html and "#c9a227" not in section_html
    bar = re.search(r"\.bar\{[^}]*\}", page._STYLE)[0]
    assert "var(--steel)" not in bar and "var(--ochre)" not in bar and "border:1px solid var(--ink)" in bar


def test_retrieval_lists_every_method_beside_its_caveat_and_defines_terms_before_the_table():
    shown = html()
    for scores in RETRIEVAL["methods"].values():
        assert f"{scores['mrr_at_5']:.3f}" in shown
    section_html = retrieval(shown)
    assert "developed against these same filings" in section_html
    terms = re.findall(r"<dt>(.*?)</dt>", section_html)
    assert terms == ["MRR@5", "NDCG@5", "Recall@5", "Gold pages"]
    assert section_html.index("<dt>Gold pages") < section_html.index("<table>")
    for meaning in ("Keyword matching.", "A vector database.", "reads a table of contents and picks"):
        assert section_html.index(meaning) > section_html.index("<table>")
    note = re.search(r'<tr class="note">.*?</tr>', section_html, re.DOTALL)[0]
    assert "developed against these same filings" in note
    rows = section_html.split('<tr class="note">')[0]
    assert rows.count('<th scope="row">') == 1


def test_the_dirty_split_is_explained():
    section = re.search(r'<section id="divergence">.*?</section>', html(), re.DOTALL)[0]
    assert "we planted an error" in section


def test_each_verdict_is_named_with_its_meaning_not_just_coloured():
    shown = html()
    for name, meaning in page.VERDICTS.items():
        assert f">{name}<" in shown and meaning in shown


def test_the_trace_shows_both_sources_their_quotes_and_the_provisional_answer():
    section = re.search(r'<section id="trace">.*?</section>', html(), re.DOTALL)[0]
    assert section.index("Source A") < section.index("Source B")
    for fragment in ("65,398", "62,789", "ACME_10K_FILING", "ACME_10K_LEDGER", "Total net sales",
                     "Page 66", "not recorded", "SOURCE_CONFLICT", "A person decides", "1.3314", "1.33"):
        assert fragment in section, fragment
    assert "4.0%" in section


def test_the_trace_states_the_question_and_the_formula_in_mono():
    section_html = section(html(), "trace")
    assert page._e(TRACE["question"]) in section_html
    assert f"<code>{page._e(TRACE['formula'])}</code>" in section_html
    assert section_html.index(page._e(TRACE["question"])) < section_html.index("Source A")


def test_the_trace_shows_the_provisional_state_as_ink_with_a_dashed_outline_and_an_hourglass():
    section_html = section(html(), "trace")
    badge = re.search(r'<span class="badge provisional">.*?</span>', section_html, re.DOTALL)[0]
    assert "PROVISIONAL" in badge and "<svg" in badge and 'aria-hidden="true"' in badge
    rule = re.search(r"\.provisional\{[^}]*\}", page._STYLE)[0]
    assert "dashed" in rule and "var(--ink)" in rule
    assert page._STYLE.count("dashed") == 1


def test_badges_use_only_the_embedded_mono_weight():
    assert "600" not in re.search(r"\.badge\{[^}]*\}", page._STYLE)[0]
    assert [weight for family, weight, _ in page._FONT_FILES if family == "Source Code Pro"] == [400]


def test_headings_never_skip_a_level_and_tile_titles_are_h2():
    shown = html()
    levels = [int(level) for level in re.findall(r"<h([1-6])[ >]", shown)]
    assert levels[0] == 1
    assert all(later - earlier <= 1 for earlier, later in itertools.pairwise(levels))
    assert all("<h2>" in tile for tile in re.findall(r'<article class="tile".*?</article>', shown, re.DOTALL))


def test_the_trace_comes_after_the_tiles_and_before_the_chart():
    shown = html()
    assert shown.index('class="tiles"') < shown.index('id="trace"') < shown.index('id="pipeline-vs-baseline"')


def test_the_page_has_a_limits_section_and_repeats_nothing_in_the_footer():
    shown = html()
    assert "<h2>Limits</h2>" in shown and "Read this first" not in shown
    footer = re.search(r"<footer>.*?</footer>", shown, re.DOTALL)[0]
    assert "synthetic" not in footer
    assert "CC BY-NC 4.0" in footer and "not affiliated with Patronus AI" in footer


def test_the_trace_is_a_real_recorded_conflict():
    trace = page.replay_trace(page.TRACE_CASE, "1.33")
    assert trace["a"]["source_id"].endswith("_FILING") and trace["b"]["source_id"].endswith("_LEDGER")
    assert (trace["a"]["value"], trace["b"]["value"]) == ("65398", "62789")
    assert "65,398" in trace["a"]["quote"]
    assert "asset turnover ratio" in trace["question"] and "/" in trace["formula"]
    assert trace["a"]["unit"] == trace["b"]["unit"] == "USD_MILLIONS"
    assert trace["answer"] == "1.3314" and trace["reference"] == "1.33"


def test_build_is_deterministic():
    assert html() == html()


def test_the_committed_page_is_up_to_date():
    committed = Path(page.OUT)
    if not committed.exists():
        pytest.skip("page not generated yet")
    truth = next(c["truth"] for c in REPORT["per_case"] if c["case_id"] == page.TRACE_CASE)
    expected = page.build(REPORT, RETRIEVAL, page.replay_trace(page.TRACE_CASE, truth))
    assert committed.read_text(encoding="utf-8") == expected
