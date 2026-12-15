"""Scoring on hand-built results."""

from datetime import date
from decimal import Decimal

import pytest

from agentic_truth_reconciler.agents.merger import reconcile
from agentic_truth_reconciler.models import (
    CallTelemetry,
    Claim,
    DivergenceType,
    ExtractedClaimSet,
    ReconciliationResult,
    Unit,
)
from agentic_truth_reconciler.orchestrator.pipeline import compute
from evals import metrics
from evals.baseline import BaselineOutput

REV, INC = "revenue_FY2017", "operating_income_FY2017"
MATCH, CONFLICT, OMISSION, DRIFT = DivergenceType


def row(value, label="Line"):
    return {"value": value, "unit": "USD_MILLIONS", "label": label, "fiscal_period": "FY2017"}


def gold_case(split="clean", b_income="50", expected=MATCH, answer="50.0%"):
    b = None if b_income is None else row(b_income)
    return {
        "split": split,
        "answer": answer,
        "answer_unit": "PERCENT",
        "formula": f"{INC} / {REV} * 100",
        "items": {
            REV: {"A": row("100"), "B": row("100"), "expected_divergence": MATCH},
            INC: {"A": row("50"), "B": b, "expected_divergence": expected},
        },
    }


def claim(key, source_id, value, label="Line", **kwargs):
    absent = value is None
    return Claim(
        key=key,
        source_id=source_id,
        value=None if absent else Decimal(value),
        unit=None if absent else Unit.USD_MILLIONS,
        source_label=None if absent else label,
        fiscal_period=None if absent else "FY2017",
        page_or_section=None,
        evidence_quote=None,
        **kwargs,
    )


def result(case_id="c1", a=None, b=None, telemetry=()):
    """Run claims through the real merger and formula."""
    a = a or [claim(REV, "A", "100"), claim(INC, "A", "50")]
    b = b or [claim(REV, "B", "100"), claim(INC, "B", "50")]
    sets = [ExtractedClaimSet(run_id="r", source_id=s, claims=c) for s, c in (("A", a), ("B", b))]
    return compute(
        ReconciliationResult(
            run_id=case_id,
            case_id=case_id,
            items=reconcile(*sets, [REV, INC]),
            formula=f"{INC} / {REV} * 100",
            answer_unit=Unit.PERCENT,
            answer=None,
            is_provisional=False,
            telemetry=list(telemetry),
        )
    )


def call(role, latency, source_id=None, model="m", tokens=(100, 10), wait=0, recorded_on=None):
    return CallTelemetry(
        role=role,
        model=model,
        latency_s=latency,
        wait_s=wait,
        input_tokens=tokens[0],
        output_tokens=tokens[1],
        source_id=source_id,
        recorded_on=recorded_on,
    )


def omitted():
    return result("c2", b=[claim(REV, "B", "100"), claim(INC, "B", None)])


def test_prf_counts_a_missing_item_as_a_false_negative():
    expected = {("c", "a"): CONFLICT, ("c", "b"): MATCH, ("c", "d"): CONFLICT}
    predicted = {("c", "a"): CONFLICT, ("c", "b"): CONFLICT, ("c", "unscored"): CONFLICT}
    scores = metrics.prf(expected, predicted)
    assert scores[CONFLICT] == {"precision": 0.5, "recall": 0.5, "f1": 0.5, "support": 2}
    assert scores[MATCH] == {"precision": None, "recall": 0, "f1": 0, "support": 1}
    assert scores[OMISSION] == {"precision": None, "recall": None, "f1": None, "support": 0}


def test_attribute_nothing_when_all_correct():
    assert metrics.attribute(result(), gold_case()) is None
    assert metrics.attribute(omitted(), gold_case("dirty", None, OMISSION)) is None


def test_attribute_unplanned_gold_key_is_the_formula():
    partial = result()
    partial.items.pop()
    assert metrics.attribute(partial, gold_case()) == "FORMULA_ERROR"


@pytest.mark.parametrize(
    "bad",
    [
        claim(INC, "B", "51"),
        claim(INC, "B", "50", invalid=True),
        claim(INC, "B", None),
        claim(INC, "B", "50", label="Operating profit"),
    ],
)
def test_attribute_wrong_claim_is_extraction(bad):
    wrong = result(b=[claim(REV, "B", "100"), bad])
    assert metrics.attribute(wrong, gold_case()) == "EXTRACTION_ERROR"


@pytest.mark.parametrize("change", [{"divergence": DRIFT}, {"value": Decimal(1)}])
def test_attribute_wrong_merge_is_reconciliation(change):
    wrong = result()
    wrong.items[1] = wrong.items[1].model_copy(update=change)
    assert metrics.attribute(wrong, gold_case()) == "RECONCILIATION_ERROR"


def test_attribute_wrong_answer_alone_is_the_formula():
    assert metrics.attribute(result(), gold_case(answer="12.0%")) == "FORMULA_ERROR"


def test_attribute_no_items_depends_on_whether_planning_succeeded():
    empty = result().model_copy(update={"items": []})
    assert metrics.attribute(empty, gold_case()) == "FORMULA_ERROR"
    planned = empty.model_copy(update={"telemetry": [call("planner", 1)]})
    assert metrics.attribute(planned, gold_case()) == "EXTRACTION_ERROR"


def test_speedup_is_all_calls_over_critical_path():
    calls = [call("planner", 2), call("worker", 3, "A"), call("worker", 5, "B")]
    assert metrics.speedup([result(telemetry=calls)]) == (10, 7)
    retried = [*calls, call("worker", 3, "A")]
    assert metrics.speedup([result(telemetry=retried)]) == (13, 8)
    assert metrics.speedup([result(telemetry=calls), result(telemetry=calls)]) == (20, 14)


def test_grounding_rates():
    claims = [
        claim(REV, "A", "1"),
        claim(REV, "B", "1", attempts=2),
        claim(INC, "A", "1", attempts=2, invalid=True),
        claim(INC, "B", None),
    ]
    assert metrics.grounding(claims) == {"claims": 3, "first_attempt": 1 / 3, "after_retry": 2 / 3}
    assert metrics.grounding([]) == {"claims": 0, "first_attempt": None, "after_retry": None}


def test_hitl_precision():
    conflict = result(b=[claim(REV, "B", "200"), claim(INC, "B", "90")])
    gold = {"c1": gold_case("dirty", expected=CONFLICT)}
    assert metrics.hitl_precision([conflict], gold) == {"routed": 2, "precision": 0.5}
    assert metrics.hitl_precision([result()], gold) == {"routed": 0, "precision": None}


def test_cost_needs_a_price_for_every_model(monkeypatch):
    monkeypatch.setitem(metrics.PRICES, "m", (Decimal("0.10"), Decimal("0.40")))
    assert metrics.cost([call("planner", 1, tokens=(10**6, 0))]) == Decimal("0.10")
    assert metrics.cost([call("planner", 1, model="unpriced")]) is None
    assert metrics.cost([]) is None


def test_percentile_of_one_value_and_none():
    assert metrics.percentile([4.0], 95) == 4.0
    assert metrics.percentile([], 50) is None
    assert metrics.percentile([1, 2, 3], 50) == 2


GOLD = {
    "c1": gold_case(),
    "c2": gold_case("dirty", None, OMISSION),
    "c3": gold_case("dirty", "90", CONFLICT),
}


def scored():
    calls = [call("planner", 2, wait=1), call("worker", 3, "A"), call("worker", 5, "B")]
    baselines = {
        "c1": (BaselineOutput(answer=Decimal(50), divergences=[DRIFT]), call("baseline", 4)),
        "c2": (BaselineOutput(answer=Decimal(9), divergences=[OMISSION]), call("baseline", 6)),
    }
    return metrics.score(
        [result(telemetry=calls), omitted()], GOLD, {"c3": "boom"}, baselines
    )


def two_model_report():
    """c1 planned and baselined by `big`, c2 by `small`; both extracted by `small`."""
    def run(case_id, model, b=None):
        calls = [call("planner", 1, model=model), call("worker", 1, "A", model="small")]
        return result(case_id, b=b, telemetry=calls)

    baselines = {
        "c1": (BaselineOutput(answer=Decimal(50), divergences=[]), call("baseline", 1, model="big")),
        "c2": (BaselineOutput(answer=Decimal(9), divergences=[]), call("baseline", 1, model="small")),
    }
    results = [run("c1", "big"), run("c2", "small", [claim(REV, "B", "100"), claim(INC, "B", None)])]
    return metrics.score(results, GOLD, {"c3": "boom"}, baselines)


def test_score_records_which_model_handled_which_cases():
    models = two_model_report()["models"]
    assert models["planner"] == {
        "big": {"cases": ["c1"], "correct": 1},
        "small": {"cases": ["c2"], "correct": 1},
    }
    assert models["baseline"] == {
        "big": {"cases": ["c1"], "correct": 1},
        "small": {"cases": ["c2"], "correct": 0},
    }
    assert models["worker"] == {"small": {"cases": ["c1", "c2"]}}


def test_markdown_names_the_models_and_flags_a_mix():
    text = metrics.render_markdown(two_model_report())
    assert "## Models used" in text
    assert "| Planner | `big` | 1 | 1 | 1/1 |" in text
    assert "| Baseline | `small` | 2 | 1 | 0/1 |" in text
    assert "mixes models" in text
    assert "mixes models" not in metrics.render_markdown(scored())


def dated_report(days):
    calls = [call("planner", 1, recorded_on=days[0]), call("worker", 1, "A", recorded_on=days[-1])]
    return metrics.score([result(telemetry=calls)], GOLD)


def test_report_gives_the_dates_the_calls_were_recorded():
    report = dated_report([date(2026, 12, 14), date(2026, 12, 15)])
    assert report["recorded"] == {"first": "2026-12-14", "last": "2026-12-15"}
    assert "Recorded 2026-12-14 to 2026-12-15." in metrics.render_markdown(report)
    same = dated_report([date(2026, 12, 15)])
    assert "Recorded 2026-12-15." in metrics.render_markdown(same)


def test_report_without_recording_dates_says_nothing_about_them():
    assert scored()["recorded"] is None
    assert "Recorded" not in metrics.render_markdown(scored())


def test_score_counts_failed_cases_as_wrong():
    report = scored()
    assert report["cases"] == 3
    assert report["failed"] == {"c3": "boom"}
    assert report["accuracy"] == {"correct": 2, "total": 3}
    assert report["extraction"] == {"correct": 8, "total": 12}
    assert report["attribution"] == {
        "EXTRACTION_ERROR": 0,
        "RECONCILIATION_ERROR": 0,
        "FORMULA_ERROR": 0,
    }
    assert report["divergence"]["pooled"][CONFLICT]["recall"] == 0
    assert report["divergence"]["pooled"][MATCH]["support"] == 4
    assert report["divergence"]["dirty"][MATCH]["support"] == 2
    assert report["detection"] == {"dirty": 2, "detected": 1, "clean": 1, "false_alarms": 0}
    assert report["performance"]["sequential_s"] == 10
    assert report["performance"]["parallel_s"] == 7
    assert report["performance"]["wait_s"] == 1
    assert report["performance"]["input_tokens"] == 300


def test_score_compares_the_baseline_per_case():
    baseline = scored()["baseline"]
    assert baseline["accuracy"] == {"correct": 1, "total": 3}
    assert baseline["detection"] == {"dirty": 2, "detected": 1, "clean": 1, "false_alarms": 1}
    assert baseline["p50_call_s"] == 5


def test_markdown_states_the_caveats():
    text = metrics.render_markdown(scored())
    for needed in (
        "synthetic",
        "model-assisted",
        "8-9",
        "computed from recorded latencies",
        "`0.01`",
        "`0.005`-`0.015`",
        "financebench_id_04980",
        "`$4.60`",
        "4.6250",
        "financebench_id_05718",
        "`$0.40`",
        "0.3890",
        "96%",
        "n/a",
    ):
        assert needed in text
    assert "Retrieval" not in text
    method = {"mrr_at_5": 0.5, "ndcg_at_5": 0.25, "recall_at_5": 0.75}
    methods = {"flat_bm25": method, "helix_dense": method, "helix_hybrid": method, "stair_toc": None}
    retrieval = {"cases": 50, "embedding_model": "bge", "methods": methods}
    text = metrics.render_markdown(scored() | {"retrieval": retrieval})
    for needed in (
        "measured on its own",
        "| Flat BM25, raw question | 0.500 | 0.250 | 0.750 |",
        "HelixDB dense",
        "HelixDB hybrid",
        "STAIR-inspired",
        "names a financial statement",
        "not recorded",
        "not a reimplementation",
    ):
        assert needed in text


@pytest.mark.parametrize(
    ("model", "input_price", "output_price"),
    [
        ("google:gemini-3.8-flash", "0.75", "3.75"),
        ("google:gemini-3.5-flash-lite", "0.30", "2.50"),
    ],
)
def test_listed_price_of_each_default_model(model, input_price, output_price):
    assert metrics.cost([call("planner", 1, model=model, tokens=(10**6, 0))]) == Decimal(input_price)
    assert metrics.cost([call("planner", 1, model=model, tokens=(0, 10**6))]) == Decimal(output_price)
