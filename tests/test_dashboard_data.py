"""The dashboard payload is built offline from recorded data and invents nothing."""

import json
from pathlib import Path

import pytest

from agentic_truth_reconciler.models import DivergenceType
from evals import dashboard_data, page

REPORTS = Path(__file__).resolve().parents[1] / "evals" / "reports"
REPORT = json.loads((REPORTS / "report.json").read_text(encoding="utf-8"))
RETRIEVAL = json.loads((REPORTS / "retrieval.json").read_text(encoding="utf-8"))
VERDICTS = {str(kind) for kind in DivergenceType}


@pytest.fixture(scope="module")
def payload() -> dict:
    return dashboard_data.build_payload(REPORT, RETRIEVAL)


def by_case(rows: list[dict]) -> dict:
    return {row["case_id"]: row for row in rows}


def test_the_payload_has_the_five_sections(payload):
    assert list(payload) == ["summary", "caveats", "cases", "retrieval", "models"]


def test_case_counts_match_the_report(payload):
    cases = payload["cases"]
    assert [c["case_id"] for c in cases] == [c["case_id"] for c in REPORT["per_case"]]
    assert len(cases) == REPORT["cases"] == 50
    assert sum(c["correct"] for c in cases) == REPORT["accuracy"]["correct"]
    assert sum(c["baseline"]["correct"] for c in cases) == REPORT["baseline"]["accuracy"]["correct"]
    assert sum(c["error_type"] == "planted" for c in cases) == REPORT["detection"]["dirty"]
    assert sum(c["error_type"] == "clean" for c in cases) == REPORT["detection"]["clean"]
    recorded = by_case(REPORT["per_case"])
    for case in cases:
        assert (case["truth"], case["correct"]) == (recorded[case["case_id"]]["truth"], recorded[case["case_id"]]["correct"])


def test_the_replayed_answers_are_the_recorded_answers(payload):
    recorded = by_case(REPORT["per_case"])
    for case in payload["cases"]:
        assert case["answer"] == recorded[case["case_id"]]["answer"], case["case_id"]


def test_summary_numbers_match_the_report(payload):
    summary = payload["summary"]
    accuracy, base = REPORT["accuracy"], REPORT["baseline"]
    assert summary["accuracy"]["all"] == {
        "cases": accuracy["total"],
        "pipeline_correct": accuracy["correct"],
        "baseline_correct": base["accuracy"]["correct"],
    }
    assert summary["accuracy"]["ceiling"] == {"correct": 48, "cases": 50}
    found, single = REPORT["detection"], base["detection"]
    assert summary["detection"] == {
        "planted": found["dirty"],
        "caught": found["detected"],
        "baseline_caught": single["detected"],
        "clean": found["clean"],
        "false_alarms": found["false_alarms"],
        "baseline_false_alarms": single["false_alarms"],
    }
    assert summary["cost_usd"] == {
        "pipeline": REPORT["performance"]["cost_usd"],
        "baseline": base["cost_usd"],
    }
    ground, extraction = REPORT["grounding"], REPORT["extraction"]
    assert summary["grounding"] == {
        "claims": ground["claims"],
        "first_attempt": ground["first_attempt"],
        "after_retry": ground["after_retry"],
        "values_correct": extraction["correct"],
        "values_total": extraction["total"],
    }


def test_the_same_model_split_is_35_against_27_and_agrees_with_the_cases(payload):
    assert payload["summary"]["accuracy"]["same_model"] == {
        "cases": 40,
        "pipeline_correct": 35,
        "baseline_correct": 27,
    }
    same = [c for c in payload["cases"] if c["models"]["planner"] == c["models"]["baseline"] == "google:gemini-3.5-flash-lite"]
    assert len(same) == 40
    assert (sum(c["correct"] for c in same), sum(c["baseline"]["correct"] for c in same)) == (35, 27)


def test_every_caveat_id_is_present_once_and_the_text_is_not_copied_elsewhere(payload):
    notes = page.caveats(REPORT, RETRIEVAL)
    assert payload["caveats"] == notes
    text = dashboard_data.to_json(payload)
    for name, note in notes.items():
        assert text.count(json.dumps(note, ensure_ascii=False)) == 1, name


def test_each_case_carries_its_plan_claims_and_verdicts(payload):
    for case in payload["cases"]:
        plan = case["plan"]
        assert plan["formula"] and plan["answer_unit"]
        keys = [item["key"] for item in plan["items"]]
        assert keys and [item["key"] for item in case["items"]] == keys
        for spec in plan["items"]:
            assert {"concept", "fiscal_period", "description"} <= set(spec)
        for item in case["items"]:
            assert item["verdict"] in VERDICTS
            assert [claim["source"] for claim in item["claims"]] == ["A", "B"]
            for claim in item["claims"]:
                assert {"source_id", "value", "unit", "page_or_section", "evidence_quote"} <= set(claim)
        assert case["provisional"] == any(item["requires_hitl"] for item in case["items"])


def test_a_conflict_keeps_both_sources_values_pages_and_quotes(payload):
    case = by_case(payload["cases"])[page.TRACE_CASE]
    item = next(i for i in case["items"] if i["key"] == "revenue_FY2020")
    a, b = item["claims"]
    assert item["verdict"] == "SOURCE_CONFLICT" and item["requires_hitl"]
    assert (a["value"], b["value"]) == ("65398", "62789")
    assert a["page_or_section"] == "Page 66" and "65,398" in a["evidence_quote"]
    assert a["source_id"].endswith("_FILING") and b["source_id"].endswith("_LEDGER")


def test_a_missing_value_stays_missing_and_is_never_filled_in(payload):
    omissions = [
        item
        for case in payload["cases"]
        for item in case["items"]
        if item["verdict"] == "SILENT_OMISSION"
    ]
    assert omissions
    for item in omissions:
        assert [c["value"] for c in item["claims"]].count(None) >= 1, item["key"]


def test_baseline_answers_are_replayed_per_case(payload):
    for case in payload["cases"]:
        assert set(case["baseline"]) == {"answer", "correct"}
    assert sum(c["baseline"]["answer"] is not None for c in payload["cases"]) == REPORT["baseline"]["answered"]


def test_retrieval_has_scores_and_the_rank_of_the_gold_page(payload):
    section = payload["retrieval"]
    assert section["methods"] == RETRIEVAL["methods"]
    assert [row["case_id"] for row in section["per_case"]] == [row["case_id"] for row in RETRIEVAL["per_case"]]
    for recorded, row in zip(RETRIEVAL["per_case"], section["per_case"], strict=True):
        assert row["gold_pages"] == recorded["gold_pages"]
        for method, found in recorded["methods"].items():
            top = found["top_5"]
            expected = next((n for n, p in enumerate(top, 1) if p in recorded["gold_pages"]), None)
            assert row["gold_rank"][method] == expected, (row["case_id"], method)


def test_models_table_lists_each_role_model_and_its_cases(payload):
    rows = payload["models"]
    expected = [
        {"role": role, "model": model, "cases": found["cases"]} | ({"correct": found["correct"]} if "correct" in found else {})
        for role, by_model in REPORT["models"].items()
        for model, found in by_model.items()
    ]
    assert rows == expected


def test_building_twice_gives_the_same_bytes(payload):
    again = dashboard_data.build_payload(REPORT, RETRIEVAL)
    assert dashboard_data.to_json(again) == dashboard_data.to_json(payload)


def test_the_committed_json_is_a_fresh_build(payload):
    committed = REPORTS / "dashboard.json"
    assert committed.exists(), "run: uv run python -m evals.dashboard_data"
    assert committed.read_text(encoding="utf-8") == dashboard_data.to_json(payload)
