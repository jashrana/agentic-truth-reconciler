"""Plotly figures for the benchmark report, shared by the dashboard and the notebook."""

import plotly.graph_objects as go

PIPELINE, BASELINE = "#2a6f97", "#c9a227"
_METHODS = {
    "flat_bm25": "Flat BM25, raw question",
    "helix_dense": "HelixDB dense vector",
    "helix_hybrid": "HelixDB hybrid (vector + BM25)",
    "stair_toc": "STAIR-inspired table of contents",
}


def _share(part: int, whole: int) -> float:
    return round(100 * part / whole, 1)


def _figure(title: str, y_title: str) -> go.Figure:
    figure = go.Figure(layout={"title": title, "barmode": "group", "template": "plotly_white"})
    figure.update_yaxes(title=y_title)
    return figure


def pipeline_vs_baseline(report: dict) -> go.Figure:
    figure = _figure("Pipeline vs single-prompt baseline", "% of cases")
    for name, colour, accuracy, found in (
        ("Pipeline", PIPELINE, report["accuracy"], report["detection"]),
        ("Baseline", BASELINE, report["baseline"]["accuracy"], report["baseline"]["detection"]),
    ):
        figure.add_bar(
            name=name,
            marker_color=colour,
            x=["Answer accuracy", "Dirty cases detected", "False alarms on clean"],
            y=[
                _share(accuracy["correct"], accuracy["total"]),
                _share(found["detected"], found["dirty"]),
                _share(found["false_alarms"], found["clean"]),
            ],
        )
    return figure


def retrieval(retrieval: dict) -> go.Figure:
    figure = _figure("Finding the evidence page in a whole filing", "score at 5")
    found = {key: scores for key, scores in retrieval["methods"].items() if scores}
    for metric, label in (("mrr_at_5", "MRR@5"), ("recall_at_5", "Recall@5")):
        figure.add_bar(
            name=label,
            x=[_METHODS[key] for key in found],
            y=[scores[metric] for scores in found.values()],
        )
    return figure


def attribution(report: dict) -> go.Figure:
    figure = _figure("Where the pipeline's errors come from", "cases")
    stages = {"Extraction": "EXTRACTION_ERROR", "Reconciliation": "RECONCILIATION_ERROR", "Formula": "FORMULA_ERROR"}
    figure.add_bar(
        x=list(stages), y=[report["attribution"][key] for key in stages.values()], marker_color=PIPELINE
    )
    return figure


def f1_by_type(report: dict) -> go.Figure:
    figure = _figure("Divergence classification F1, dirty split", "F1")
    scored = {kind: s["f1"] for kind, s in report["divergence"]["dirty"].items() if s["f1"] is not None}
    figure.add_bar(x=list(scored), y=list(scored.values()), marker_color=PIPELINE)
    return figure
