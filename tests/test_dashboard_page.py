"""The interactive dashboard is one offline file built from dashboard.json, with its logic tested in node."""

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from evals import dashboard_page, page

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = json.loads((ROOT / "evals" / "reports" / "dashboard.json").read_text(encoding="utf-8"))
NODE = shutil.which("node")


def not_recorded(value) -> bool:
    """The one rule for a field the recorded data does not have: null, empty, or the string "null"."""
    return value is None or str(value).strip() == "" or value == "null"


def leaves(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from leaves(value)
    elif isinstance(node, list):
        for value in node:
            yield from leaves(value)
    else:
        yield node


def embedded(html: str, name: str) -> dict:
    return json.loads(re.search(rf'<script type="application/json" id="{name}">(.*?)</script>', html, re.DOTALL)[1])


def code(html: str) -> str:
    return re.search(r"<script>(.*?)</script>", html, re.DOTALL)[1]


def style(html: str) -> str:
    return re.search(r"<style>(.*?)</style>", html, re.DOTALL)[1]


@pytest.fixture(scope="module")
def shown() -> str:
    return dashboard_page.build(PAYLOAD)


def test_the_payload_is_embedded_unchanged_even_where_it_says_null(shown):
    assert embedded(shown, "data") == PAYLOAD
    here = sum(not_recorded(v) and v == "null" for v in leaves(embedded(shown, "data")))
    assert here == sum(not_recorded(v) and v == "null" for v in leaves(PAYLOAD)) > 0


def test_text_in_the_data_cannot_close_the_script_or_inject_markup():
    hostile = copy.deepcopy(PAYLOAD)
    hostile["cases"][0]["items"][0]["claims"][0]["evidence_quote"] = "</script><img src=x onerror=alert(1)>"
    html = dashboard_page.build(hostile)
    assert "</script><img" not in html and "<img src=x" not in html
    assert embedded(html, "data") == hostile


def test_the_page_is_one_file_with_no_external_requests(shown):
    assert not re.search(r"<script[^>]*\ssrc=", shown) and not re.search(r'<link(?![^>]*href="data:,")', shown) and "<iframe" not in shown
    assert not re.search(r'<(?!a )[a-z]+[^>]*(?:src|href)="https?:', shown)
    assert "@import" not in shown and "url(http" not in shown
    for call in ("fetch(", "XMLHttpRequest", "import(", "WebSocket", "sendBeacon", "innerHTML"):
        assert call not in code(shown), call
    assert shown.count("data:font/woff2;base64,") == 4
    assert "<noscript>" in shown


def test_the_static_results_page_link_is_absolute_and_opens_outside_the_streamlit_frame(shown):
    link = re.search(r"<a ([^>]*)>Static results page</a>", shown)[1]
    assert 'href="https://jashrana.github.io/agentic-truth-reconciler/"' in link
    assert 'target="_blank"' in link and 'rel="noopener"' in link


def test_every_caveat_text_appears_once_in_the_whole_file(shown):
    for name, text in PAYLOAD["caveats"].items():
        assert shown.count(json.dumps(text, ensure_ascii=False)[1:-1]) == 1, name


def test_build_is_deterministic(shown):
    assert dashboard_page.build(PAYLOAD) == shown


def test_the_committed_page_is_up_to_date(shown):
    committed = Path(dashboard_page.OUT)
    assert committed.exists(), "run: uv run python -m evals.dashboard_page"
    assert committed.read_text(encoding="utf-8") == shown


def test_one_helper_decides_what_is_not_recorded(shown):
    js = code(shown)
    assert js.count("function notRecorded(") == 1
    assert js.count('"null"') == 1
    assert js.count("notRecorded(") >= 8


def test_there_are_five_views_and_no_audit_tab(shown):
    tabs = re.search(r"const TABS = \[(.*?)\];", code(shown), re.DOTALL)[1]
    assert re.findall(r'"([A-Za-z ]+)"\]', tabs) == ["Overview", "Our system vs one prompt", "Cases", "Retrieval", "Limits"]
    assert "audit" not in tabs.lower()
    assert 'role="tablist"' in shown and "aria-selected" in code(shown)


def test_the_design_rules_hold_in_the_stylesheet(shown):
    css = style(shown)
    assert page.TOKENS in css
    assert not re.search(r"box-shadow|text-shadow|gradient", css)
    assert "prefers-reduced-motion" in css and ":focus-visible" in css and "overflow-wrap:anywhere" in css
    assert css.count("dashed") == 1  # the provisional badge only
    assert css.count(page.PIPELINE) == 1 and css.count(page.BASELINE) == 1  # defined once, as tokens
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    for kind, (text, tint) in page._COLOURS.items():
        used = [selector.strip() for selector, body in rules if text in body or tint in body]
        assert used and all(selector.startswith(f".v-{kind}") for selector in used), kind


def test_the_ui_data_comes_from_the_page_module_not_a_copy(shown):
    ui = embedded(shown, "ui")
    assert list(ui["verdicts"]) == list(page.VERDICTS)
    assert ui["verdicts"]["SOURCE_CONFLICT"] == page.VERDICTS["SOURCE_CONFLICT"]
    assert [m["name"] for m in ui["methods"].values()] == [name for name, _ in page._METHODS.values()]
    assert ui["upper_bound"] == page.UPPER_BOUND
    assert ui["units"] == page._UNITS and ui["gloss"] == [list(g) for g in page._GLOSS]
    assert ui["trace_case"] == page.TRACE_CASE
    assert ui["labels"] == page.LABELS
    assert f'<template id="hourglass">{page.HOURGLASS}</template>' in shown


@pytest.fixture(scope="module")
def logic(shown, tmp_path_factory):
    if not NODE:
        pytest.skip("node is not installed")
    work = tmp_path_factory.mktemp("logic")
    (work / "page.js").write_text(code(shown), encoding="utf-8")
    (work / "data.json").write_text(json.dumps(PAYLOAD), encoding="utf-8")
    (work / "ui.json").write_text(json.dumps(embedded(shown, "ui")), encoding="utf-8")
    (work / "run.js").write_text(RUNNER, encoding="utf-8")
    done = subprocess.run([NODE, "run.js"], cwd=work, capture_output=True, text=True, encoding="utf-8", check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


RUNNER = r"""
const vm = require("vm"), fs = require("fs");
const read = (name) => fs.readFileSync(name, "utf8");
const DATA = JSON.parse(read("data.json"));
const files = { data: "data.json", ui: "ui.json" };
const ctx = { document: { getElementById: (id) => ({ textContent: read(files[id]) }) } };
vm.createContext(ctx);
vm.runInContext(read("page.js"), ctx);
const L = ctx.Logic;
const claim = (over) => Object.assign({ value: "100", unit: "USD_MILLIONS", evidence_quote: "q", invalid: false, attempts: 1 }, over);
const all = { group: "all", type: "all" };
const none = { q: "", verdict: "all", result: "all", type: "all" };
const out = {
  notRecorded: [null, undefined, "", "   ", "null", 0, "0", "x", false].map((v) => L.notRecorded(v)),
  groups: L.groups(),
  all: L.accuracy(L.barRows(all)),
  planted: L.accuracy(L.barRows({ group: "all", type: "planted" })),
  clean: L.accuracy(L.barRows({ group: "all", type: "clean" })),
  byGroup: L.groups().map((g) => [g, L.accuracy(L.barRows({ group: g, type: "all" }))]),
  scopeAll: L.accuracyScope("all"),
  scopeSame: L.accuracyScope("same"),
  wrong: L.filterCases(Object.assign({}, none, { result: "wrong" })).length,
  right: L.filterCases(Object.assign({}, none, { result: "correct" })).length,
  plantedCases: L.filterCases(Object.assign({}, none, { type: "planted" })).length,
  conflict: L.filterCases(Object.assign({}, none, { verdict: "SOURCE_CONFLICT" })).map((c) => c.case_id),
  search: L.filterCases(Object.assign({}, none, { q: " 04412 " })).map((c) => c.case_id),
  searchKey: L.filterCases(Object.assign({}, none, { q: "revenue_FY2020" })).length,
  sortedIds: L.sortCases(L.filterCases(none), "case", "asc").map((c) => c.case_id),
  sortedDesc: L.sortCases(L.filterCases(none), "case", "desc").map((c) => c.case_id),
  sortedPipeline: L.sortCases(L.filterCases(none), "pipeline", "desc").map((c) => c.correct),
  evidence: [
    claim({ invalid: true }),
    claim({ value: null, evidence_quote: "a wrong period" }),
    claim({ value: "null", evidence_quote: null }),
    claim({ attempts: 2 }),
    claim({}),
    claim({ evidence_quote: "null" }),
  ].map((c) => L.evidenceStatus(c)),
  diff: [
    L.diffVsA(claim({ value: "65398" }), claim({ value: "62789" })),
    L.diffVsA(claim({ value: "10" }), claim({ value: "10" })),
    L.diffVsA(claim({ value: "10" }), claim({ value: "12" })),
    L.diffVsA(claim({ value: "10" }), claim({ value: "10", unit: "USD_THOUSANDS" })),
    L.diffVsA(claim({ value: "10" }), claim({ value: null })),
    L.diffVsA(claim({ value: "null" }), claim({ value: "10" })),
    L.diffVsA(claim({ value: "0" }), claim({ value: "5" })),
  ],
  missed: Object.keys(DATA.retrieval.methods).map((m) => [m, L.missed(m).length]),
  rank: [L.rankText(null), L.rankText(undefined), L.rankText(3)],
  shown: [L.shown(null, "x"), L.shown("null", "x"), L.shown("", "x"), L.shown("0", "x"), L.shown("Page 66", "x")],
  values: DATA.cases.flatMap((c) => c.items.map((i) => [c.case_id, i.key, i.verdict, L.valueLine(i)])),
  verdicts: L.verdictsOf(DATA.cases.find((c) => c.case_id === "financebench_id_04412")),
};
console.log(JSON.stringify(out));
"""


def test_not_recorded_means_null_empty_or_the_string_null(logic):
    values = [None, None, "", "   ", "null", 0, "0", "x", False]
    assert logic["notRecorded"] == [not_recorded(v) for v in values]


def test_the_bars_filter_by_model_group_and_error_type(logic):
    assert logic["all"] == {"n": 50, "pipeline": 44, "baseline": 36}
    summary = PAYLOAD["summary"]["detection"]
    assert logic["planted"]["n"] == summary["planted"] and logic["clean"]["n"] == summary["clean"]
    assert logic["planted"]["pipeline"] + logic["clean"]["pipeline"] == 44
    assert logic["planted"]["baseline"] + logic["clean"]["baseline"] == 36
    groups = dict(logic["byGroup"])
    assert sum(a["n"] for a in groups.values()) == 50 and len(logic["groups"]) == 2
    assert groups["google:gemini-3.5-flash-lite"] == {"n": 40, "pipeline": 35, "baseline": 27}


def test_the_overview_toggle_changes_the_scope_and_the_caveat(logic):
    assert (logic["scopeAll"]["n"], logic["scopeAll"]["pipeline"], logic["scopeAll"]["baseline"]) == (50, 44, 36)
    assert (logic["scopeSame"]["n"], logic["scopeSame"]["pipeline"], logic["scopeSame"]["baseline"]) == (40, 35, 27)
    assert logic["scopeAll"]["caveat"] == PAYLOAD["caveats"]["ceiling"]
    assert logic["scopeSame"]["caveat"] != logic["scopeAll"]["caveat"]
    assert "48 of 50" in logic["scopeSame"]["caveat"] and "all 50 questions only" in logic["scopeSame"]["caveat"]


def test_the_case_list_filters_searches_and_sorts(logic):
    assert (logic["wrong"], logic["right"]) == (6, 44)
    assert logic["plantedCases"] == PAYLOAD["summary"]["detection"]["planted"]
    assert "financebench_id_04412" in logic["conflict"] and len(logic["conflict"]) < 50
    assert logic["search"] == ["financebench_id_04412"]
    assert logic["searchKey"] >= 1
    assert logic["sortedIds"] == sorted(logic["sortedIds"]) and logic["sortedDesc"] == logic["sortedIds"][::-1]
    assert logic["sortedPipeline"] == sorted(logic["sortedPipeline"], reverse=True)
    assert "SOURCE_CONFLICT" in logic["verdicts"]


def test_the_evidence_status_says_whether_the_quote_was_found(logic):
    failed, no_value, string_null, retried, first_try, no_quote = logic["evidence"]
    assert failed.startswith("Failed the quote check")
    assert no_value.startswith("Not checked") and string_null.startswith("Not checked")
    assert retried == "Quote check passed after one retry: the quote was found word for word in the source."
    assert first_try == "Quote check passed on the first try: the quote was found word for word in the source."
    assert no_quote == "No quote was recorded."


def test_the_diff_against_source_a_is_exact_or_says_why_not(logic):
    conflict, same, above, units, no_b, no_a, zero = logic["diff"]
    assert "2,609" in conflict and "below" in conflict and "4%" in conflict
    assert same == "The ledger equals the filing."
    assert "above" in above and "20%" in above
    assert units.startswith("Not comparable") and "usd millions" in units.lower() and "usd thousands" in units.lower()
    assert no_b == "The ledger (Source B) has no recorded value."
    assert no_a == "The filing (Source A) has no recorded value, so there is nothing to compare."
    assert "above" in zero and "%" not in zero


def test_a_missed_case_has_no_rank_to_show(logic):
    methods = dict(logic["missed"])
    expected = {
        m: sum(row["gold_rank"][m] is None for row in PAYLOAD["retrieval"]["per_case"])
        for m in PAYLOAD["retrieval"]["methods"]
    }
    assert methods == expected and methods["stair_toc"] == 1
    assert logic["rank"][0] == logic["rank"][1] == "not in the top 5"
    assert not re.search(r"\d", logic["rank"][0].replace("top 5", "")) and logic["rank"][2] == "ranked 3"


def test_a_missing_field_reads_as_the_fallback(logic):
    assert logic["shown"] == ["x", "x", "x", "0", "Page 66"]


def test_the_value_line_says_what_kind_of_value_it_is(logic):
    lines = {(case, key): (verdict, line) for case, key, verdict, line in logic["values"]}
    assert lines[("financebench_id_04412", "revenue_FY2020")] == (
        "SOURCE_CONFLICT",
        "Provisional value (Filing, Source A): 65,398 USD millions",
    )
    assert lines[("financebench_id_02608", "net_income_FY2015")][1] == "Reconciled value: 1,233 USD millions"
    assert lines[("financebench_id_02981", "revenue_FY2020")][1] == "Value used (Filing only, Source A): 11,303 USD millions"
    assert lines[("financebench_id_03882", "accounts_receivable_FY2020")][1] == "Value used (Filing, Source A): 1,615.9 USD millions"


def test_only_a_confirmed_match_is_called_reconciled_and_every_value_uses_the_unit_source_a_recorded(logic):
    unit_of_a = {
        (case["case_id"], item["key"]): next(c["unit"] for c in item["claims"] if c["source"] == "A")
        for case in PAYLOAD["cases"]
        for item in case["items"]
    }
    assert len(logic["values"]) == len(unit_of_a) > 100
    for case, key, verdict, line in logic["values"]:
        assert line, (case, key)
        assert ("Reconciled value" in line) == (verdict == "CONFIRMED_MATCH"), (case, key)
        assert page._UNITS[unit_of_a[(case, key)]] in line and "USD:" not in line, (case, key)


def test_the_four_overview_tiles_are_two_by_two_and_stack_on_a_phone(shown):
    css = style(shown)
    assert re.search(r"\.tiles\{[^}]*grid-template-columns:repeat\(2,1fr\)[^}]*grid-auto-rows:1fr", css)
    assert re.search(r"@media\(max-width:699px\)\{\.tiles\{grid-template-columns:1fr;grid-auto-rows:auto\}\}", css)
    assert "Reconciled value in USD" not in code(shown)


def test_in_page_links_set_the_hash_instead_of_following_the_href(shown):
    """Inside a Streamlit srcdoc iframe a bare #fragment resolves against the parent URL and loads the app in the frame."""
    js = code(shown)
    assert 'a[href^="#"]' in js and "preventDefault()" in js and "location.hash = " in js


def page_text(shown: str) -> str:
    body = re.sub(r"<script.*?</script>|<style>.*?</style>|<template.*?</template>", " ", shown, flags=re.DOTALL)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))


def test_baseline_and_quote_check_are_defined_once_in_the_header(shown):
    body = page_text(shown)
    assert body.count(page.LABELS["baseline_means"]) == 1 and body.count(page.LABELS["quote_check_means"]) == 1
    assert shown.index('class="terms"') < shown.index('id="tabs"')
    assert page.LABELS["baseline_means"] not in code(shown)


def test_the_script_shows_plain_labels_from_the_shared_mapping_and_no_old_jargon(shown):
    js = code(shown)
    for old in ("Pipeline", "Baseline", "Grounding", "PROVISIONAL", "dirty", "Precision", "Single-prompt"):
        assert not re.search(rf"\b{old}\b", js), old
    assert not re.search(r"(?<!filing \()(?<!filing, )(?<!Filing only, )Source A|(?<!ledger \()Source B", js, re.IGNORECASE)
    assert "UI.labels" in js and 'class: "code"' in js
    for text in (page.LABELS["baseline"], page.LABELS["provisional"]):
        assert text not in js  # the words come from the mapping, never a second copy
    assert js.count(page.LABELS["pipeline"]) == 1  # only the tab name, which is read before the data loads


def test_a_badge_is_the_plain_label_with_the_code_name_small_in_mono(shown):
    css = style(shown)
    assert re.search(r"\.badge small\{[^}]*var\(--mono\)", css)
    assert "var(--mono)" not in re.search(r"\.badge\{[^}]*\}", css)[0]


def test_every_number_in_the_overview_comes_with_its_noun(shown):
    js = code(shown)
    for noun in ("questions answered correctly", "planted errors caught", "cases without a planted error flagged", "quotes", "values read correctly"):
        assert noun in js, noun
