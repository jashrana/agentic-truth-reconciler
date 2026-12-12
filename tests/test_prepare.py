import json
import random
from collections import Counter
from decimal import Decimal

import pytest

from agentic_truth_reconciler.models import DivergenceType
from scripts.prepare_financebench import build, check_case, perturb

EVIDENCE = "(In millions)\nTotalrevenues\n$\n1,000\nCost of sales\n(400)\nOther income\n7"
USED = ["revenue_FY2019", "cogs_FY2019"]
KINDS = ("SOURCE_CONFLICT", "SILENT_OMISSION", "SCHEMA_DRIFT")


def row(concept, label, value, unit="USD_MILLIONS"):
    return {
        "concept": concept,
        "fiscal_period": "FY2019",
        "label": label,
        "value": value,
        "unit": unit,
        "page": 1,
    }


def case(i=0, formula="revenue_FY2019 + cogs_FY2019", **changes):
    rows = [
        row("revenue", "Total revenues", "1000"),
        row("cogs", "Cost of sales", "-400"),
        row(None, "Other income", "7"),
    ]
    base = {"case_id": f"id_{i:02d}", "answer_unit": "USD_MILLIONS", "formula": formula}
    return {**base, "rows": rows, **changes}


def record(i=0):
    return {
        "financebench_id": f"id_{i:02d}",
        "company": "Co",
        "doc_name": f"CO_{i}",
        "question": "What is it? Answer in USD millions.",
        "answer": "$600.00",
        "evidence": [{"evidence_text": EVIDENCE, "evidence_page_num": 1}],
    }


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def built(tmp_path):
    records = [record(i) for i in range(50)]
    problems = build(records, [case(i) for i in range(50)], tmp_path, tmp_path / "review.md")
    assert problems == []
    names = ("clean_split", "dirty_split", "gold_labels")
    return tuple(load(tmp_path / f"{name}.json") for name in names)


def test_split_balance(built):
    clean, dirty, gold = built
    assert (len(clean), len(dirty), len(gold)) == (25, 25, 50)
    kinds = Counter(i["expected_divergence"] for g in gold.values() for i in g["items"].values())
    assert sorted(kinds[k] for k in KINDS) == [8, 8, 9]


def test_gold_holds_only_formula_inputs(built):
    clean, _, gold = built
    entry = gold[clean[0]["case_id"]]
    assert sorted(entry["items"]) == sorted(USED)
    assert entry["answer"] == "$600.00"
    item = entry["items"]["revenue_FY2019"]
    assert item["A"] == item["B"]


def test_splits_leak_nothing(built):
    cases = built[0] + built[1]
    for entry in cases:
        assert set(entry) == {"case_id", "company", "doc_name", "question", "sources"}
    ledgers = " ".join(c["sources"][1]["content"] for c in cases).lower()
    for word in ("expected", "formula", "answer", "discrepancy", "omitted", "perturb"):
        assert word not in ledgers


def test_build_is_reproducible(tmp_path):
    records = [record(i) for i in range(50)]
    cases = [case(i) for i in range(50)]
    for name in ("one", "two"):
        build(records, cases, tmp_path / name, tmp_path / name / "review.md")
    assert load(tmp_path / "one" / "dirty_split.json") == load(tmp_path / "two" / "dirty_split.json")


@pytest.mark.parametrize("value", ["1000", "0.9", "-461", "7"])
def test_conflict_shifts_three_to_seven_percent(value):
    rows = [row("revenue", "Revenue", value)]
    for seed in range(50):
        (new,), key = perturb(rows, ["revenue_FY2019"], "SOURCE_CONFLICT", random.Random(seed))
        assert key == "revenue_FY2019"
        assert Decimal("0.03") <= abs(Decimal(new["value"]) / Decimal(value) - 1) <= Decimal("0.07")


def test_omission_removes_one_used_row():
    rows = case()["rows"]
    new, key = perturb(rows, USED, DivergenceType.SILENT_OMISSION, random.Random(1))
    assert key in USED
    assert len(new) == len(rows) - 1
    assert any(r["concept"] is None for r in new)


def test_drift_keeps_the_printed_number():
    changed = set()
    for seed in range(50):
        rows = case()["rows"]
        new, _ = perturb(rows, USED, DivergenceType.SCHEMA_DRIFT, random.Random(seed))
        assert [r["value"] for r in new] == [r["value"] for r in rows]
        (pair,) = [(a, b) for a, b in zip(rows, new, strict=True) if a != b]
        field = next(f for f in ("label", "unit") if pair[0][f] != pair[1][f])
        if field == "unit":
            assert pair[1]["unit"] == "USD_THOUSANDS"
        changed.add(field)
    assert changed == {"label", "unit"}


def test_drift_only_renames_rows_not_in_millions():
    rows = [row("revenue", "Revenue", "5", unit="USD_THOUSANDS")]
    for seed in range(20):
        (new,), _ = perturb(rows, ["revenue_FY2019"], "SCHEMA_DRIFT", random.Random(seed))
        assert new["unit"] == "USD_THOUSANDS" and new["label"] != "Revenue"


def test_check_case_passes_good_case():
    assert check_case(record(), case()) == []


@pytest.mark.parametrize(
    "bad,message",
    [
        (case(formula="revenue_FY2019"), "self-check"),
        (case(formula="revenue_FY2018"), "revenue_FY2018"),
        (case(rows=[*case()["rows"], row(None, "Goodwill", "7")]), "label"),
        (case(rows=[*case()["rows"], row(None, "Other income", "99")]), "number"),
        (case(rows=[*case()["rows"], row("cogs", "Cost of sales", "-400")]), "duplicate"),
    ],
    ids=["wrong formula", "missing key", "unknown label", "unknown number", "duplicate key"],
)
def test_check_case_reports(bad, message):
    assert any(message in problem for problem in check_case(record(), bad))


def test_review_lists_failures_first(tmp_path):
    records = [record(i) for i in range(2)]
    cases = [case(0), case(1, formula="revenue_FY2019")]
    problems = build(records, cases, tmp_path, tmp_path / "review.md")
    assert len(problems) == 1 and problems[0].startswith("id_01")
    review = (tmp_path / "review.md").read_text(encoding="utf-8")
    assert review.index("id_01") < review.index("## id_00")
