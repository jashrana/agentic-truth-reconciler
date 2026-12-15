"""The figures read report numbers and invent none."""

from agentic_truth_reconciler import charts

REPORT = {
    "accuracy": {"correct": 44, "total": 50},
    "detection": {"dirty": 25, "detected": 25, "clean": 20, "false_alarms": 2},
    "baseline": {
        "accuracy": {"correct": 36, "total": 50},
        "detection": {"dirty": 25, "detected": 22, "clean": 20, "false_alarms": 4},
    },
    "attribution": {"EXTRACTION_ERROR": 5, "RECONCILIATION_ERROR": 0, "FORMULA_ERROR": 4},
    "divergence": {"dirty": {"SOURCE_CONFLICT": {"f1": 1.0}, "SCHEMA_DRIFT": {"f1": None}}},
}
RETRIEVAL = {
    "methods": {
        "flat_bm25": {"mrr_at_5": 0.05, "ndcg_at_5": 0.06, "recall_at_5": 0.1},
        "stair_toc": {"mrr_at_5": 0.98, "ndcg_at_5": 0.96, "recall_at_5": 0.96},
    }
}


def values(figure):
    return {trace.name: list(trace.y) for trace in figure.data}


def test_accuracy_figure_is_percent_of_cases_for_both_systems():
    figure = charts.pipeline_vs_baseline(REPORT)
    assert list(figure.data[0].x) == ["Answer accuracy", "Dirty cases detected", "False alarms on clean"]
    assert values(figure) == {"Pipeline": [88.0, 100.0, 10.0], "Baseline": [72.0, 88.0, 20.0]}


def test_retrieval_figure_has_one_bar_group_per_method():
    figure = charts.retrieval(RETRIEVAL)
    assert values(figure) == {"MRR@5": [0.05, 0.98], "Recall@5": [0.1, 0.96]}
    assert list(figure.data[0].x) == ["Flat BM25, raw question", "STAIR-inspired table of contents"]


def test_retrieval_figure_skips_a_method_with_no_recording():
    retrieval = {"methods": RETRIEVAL["methods"] | {"stair_toc": None}}
    assert list(charts.retrieval(retrieval).data[0].x) == ["Flat BM25, raw question"]


def test_attribution_figure_counts_each_stage():
    figure = charts.attribution(REPORT)
    assert list(figure.data[0].x) == ["Extraction", "Reconciliation", "Formula"]
    assert list(figure.data[0].y) == [5, 0, 4]


def test_f1_figure_leaves_out_types_without_support():
    figure = charts.f1_by_type(REPORT)
    assert list(figure.data[0].x) == ["SOURCE_CONFLICT"]
