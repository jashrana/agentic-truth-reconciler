"""Build the single-file results page from the recorded reports. No server, no CDN, no script.

uv run python -m evals.page
"""

import asyncio
import base64
import html
import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path

from agentic_truth_reconciler.llm import LLM, load_models
from agentic_truth_reconciler.models import Case, DivergenceType
from agentic_truth_reconciler.orchestrator.pipeline import run_case

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "evals" / "reports"
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "docs" / "index.html"
REPO = "https://github.com/jashrana/agentic-truth-reconciler"

TRACE_CASE = "financebench_id_04412"  # a recorded conflict the pipeline resolved correctly
UNSCORABLE = 2  # cases whose printed answer no exact value can match; see report.md

# name -> meaning. Colour carries a verdict and nothing else.
VERDICTS = {
    "CONFIRMED_MATCH": "The sources agree.",
    "SOURCE_CONFLICT": "The sources disagree beyond 0.5%. A person decides.",
    "SILENT_OMISSION": "The ledger is missing a line the filing has.",
    "SCHEMA_DRIFT": "Same fact under another label, period or unit scale.",
}
_COLOURS = {
    "CONFIRMED_MATCH": ("#1c6b3a", "#e6f4ec"),
    "SOURCE_CONFLICT": ("#a4262c", "#fbeaea"),
    "SILENT_OMISSION": ("#8a4b00", "#fdf0dc"),
    "SCHEMA_DRIFT": ("#5b3aa6", "#efeafa"),
}
_METHODS = {
    "flat_bm25": "Flat BM25, raw question",
    "helix_dense": "HelixDB dense vector",
    "helix_hybrid": "HelixDB hybrid (vector + BM25)",
    "stair_toc": "STAIR-inspired table-of-contents selection",
}
_UNITS = {
    "USD": "USD",
    "USD_THOUSANDS": "USD thousands",
    "USD_MILLIONS": "USD millions",
    "USD_BILLIONS": "USD billions",
    "PERCENT": "percent",
    "RATIO": "ratio",
    "COUNT": "count",
}
_GLOSS = (
    ("MRR@5", "How high the right page ranks among the top five results. 1.0 means it is always first."),
    ("NDCG@5", "The same idea, giving more credit to higher ranks."),
    ("Recall@5", "How often the right page appears in the top five at all."),
    ("Gold pages", "The pages where a person marked the evidence for each question."),
    ("BM25", "Keyword matching."),
    ("HelixDB", "A vector database. Dense ranks by meaning; hybrid mixes meaning and keywords."),
    ("STAIR-inspired", "A language model reads a table of contents and picks the sections to open."),
)
# A phrase in a report.md caveat -> the page caveats that cover it. A test fails if the report
# gains a caveat that no page caveat covers.
COVERS = {
    "synthetic": ("synthetic",),
    "model-assisted": ("gold",),
    "8-9 cases": ("per_type",),
    "printed rounding": ("rounding",),
    "Two cases cannot be scored": ("ceiling", "unscorable"),
}
_FONT_FILES = (
    ("Source Serif 4", 600, "source-serif-4-latin-600-normal.woff2"),
    ("Source Sans 3", 400, "source-sans-3-latin-400-normal.woff2"),
    ("Source Sans 3", 600, "source-sans-3-latin-600-normal.woff2"),
    ("Source Code Pro", 400, "source-code-pro-latin-400-normal.woff2"),
)
PIPELINE, BASELINE, INK = "#2a6f97", "#c9a227", "#1b2330"


def _e(value) -> str:
    return html.escape(str(value), quote=True)


def _fraction(counts: dict, part: str, whole: str) -> str:
    return f"{counts[part]}/{counts[whole]}"


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%"


def _model_split(report: dict) -> list[tuple[int, int, int]] | None:
    """(cases, pipeline correct, baseline correct) for each set of cases that shared one model."""
    planner = {tuple(g["cases"]): g["correct"] for g in report["models"]["planner"].values()}
    baseline = {tuple(g["cases"]): g["correct"] for g in report["models"]["baseline"].values()}
    if len(planner) < 2 or planner.keys() != baseline.keys():
        return None
    return [(len(cases), planner[cases], baseline[cases]) for cases in sorted(planner, key=len)]


def caveats(report: dict, retrieval: dict) -> dict[str, str]:
    """Every caveat the page states, by id. Each is stated once, where it changes how to read a number."""
    total = report["cases"]
    supports = [s["support"] for kind, s in report["divergence"]["dirty"].items() if kind != "CONFIRMED_MATCH"]
    notes = {
        "synthetic": (
            "The second source is a synthetic ledger: we built it from the filing's own figures and "
            "changed some lines on purpose, so these are not real-world disagreements."
        )
    }
    if split := _model_split(report):
        small, large = split[0][0], split[-1][0]
        if len(split) == 2:
            notes["models"] = (
                f"{small} of the {total} cases ran on a different model from the other {large}; "
                f"the {large} same-model cases are the fairer comparison."
            )
        else:
            notes["models"] = "The cases did not all run on the same model, so compare within one model."
    notes |= {
        "ceiling": (
            "Two reference answers are rounded so coarsely that even the exact value fails the match, "
            f"so a perfect run scores {total - UNSCORABLE}/{total}."
        ),
        "per_type": (
            f"{min(supports)}-{max(supports)} cases per error type, so one miss moves recall by more "
            "than 10 points."
        ),
        "unpriced": f"Excludes {retrieval['toc_calls']['recorded']} table-of-contents retrieval calls.",
        "grounding": (
            "Grounding checks that the quote is in the source, not that the value was read correctly. "
            f"That is scored separately: {_fraction(report['extraction'], 'correct', 'total')} claims."
        ),
        "gold": "The correct line items and formulas were drafted by Claude and reviewed by a person.",
        "rounding": (
            "An answer counts as correct if it is within 0.5% of the reference or within its printed "
            "rounding. That is loose for small ratios: an answer of 0.01 accepts anything from 0.005 to 0.015."
        ),
        "unscorable": (
            "The two answers that cannot be matched are financebench_id_04980 ($4.60 against 4.6250) "
            "and financebench_id_05718 ($0.40 against 0.3890)."
        ),
        "stair": (
            "The table-of-contents method is inspired by STAIR (Kumar et al., arXiv:2609.03874), not a "
            "reimplementation: STAIR is a fine-tuned model, while here a general language model reads a "
            "table of contents that code extracted. It is the only method that calls a language model. "
            "Its heading rules were developed against these same filings, with no holdout, and every "
            "question names a financial statement, so do not expect the same score on open-ended questions."
        ),
    }
    return notes


def _scroll(content: str, label: str) -> str:
    """Keep a wide table readable on a phone by scrolling it, not the page."""
    return (
        '<p class="hint">Scroll sideways to see every column.</p>'
        f'<div class="scroll" tabindex="0" role="region" aria-label="{_e(label)}">{content}</div>'
    )


def _tile(key: str, label: str, figure: str, details: list[str], caveat: str) -> str:
    lines = "".join(f"<p>{line}</p>" for line in details)
    return (
        f'<article class="tile" id="{key}"><h3>{label}</h3><p class="figure">{figure}</p>'
        f'{lines}<p class="caveat">{_e(caveat)}</p></article>'
    )


def _tiles(report: dict, notes: dict) -> str:
    accuracy, base = report["accuracy"], report["baseline"]
    found, single = report["detection"], base["detection"]
    ground, perf = report["grounding"], report["performance"]
    accuracy_lines = [
        f"{_percent(accuracy['correct'], accuracy['total'])} of cases answered correctly",
        (
            "Single-prompt baseline (one model, no pipeline): "
            f"{_fraction(base['accuracy'], 'correct', 'total')} "
            f"({_percent(base['accuracy']['correct'], base['accuracy']['total'])})"
        ),
    ]
    if split := _model_split(report):
        cases, ours, theirs = split[-1]
        accuracy_lines.append(f"Same-model cases ({cases}): {ours}/{cases} vs {theirs}/{cases}")
    return "".join(
        [
            _tile(
                "accuracy",
                "Answer accuracy",
                _fraction(accuracy, "correct", "total"),
                accuracy_lines,
                notes["ceiling"],
            ),
            _tile(
                "detection",
                "Planted errors",
                _fraction(found, "detected", "dirty"),
                [
                    "planted errors caught",
                    f"{_fraction(found, 'false_alarms', 'clean')} false alarms on clean cases",
                    (
                        f"Baseline: {_fraction(single, 'detected', 'dirty')} caught, "
                        f"{_fraction(single, 'false_alarms', 'clean')} false alarms"
                    ),
                ],
                notes["per_type"],
            ),
            _tile(
                "cost",
                "Cost at list price",
                f"${perf['cost_usd']:.2f}",
                [f"${perf['cost_usd']:.2f} pipeline, ${base['cost_usd']:.2f} baseline"],
                notes["unpriced"],
            ),
            _tile(
                "grounding",
                "Quote grounding",
                f"{ground['first_attempt']:.1%}",
                [
                    "of quotes found verbatim in the source on the first try",
                    f"{ground['after_retry']:.1%} after one retry ({ground['claims']} claims)",
                ],
                notes["grounding"],
            ),
        ]
    )


def _badge(kind: str) -> str:
    text, tint = _COLOURS[kind]
    return f'<span class="badge" style="color:{text};background:{tint};border-color:{text}">{kind}</span>'


def _amount(side: dict) -> str:
    return f"{Decimal(side['value']):,} {_e(_UNITS.get(side['unit'], side['unit']))}"


def _source(title: str, side: dict) -> str:
    return (
        f'<article class="source"><h3>{title}</h3><p class="amount">{_amount(side)}</p>'
        f'<p class="where">{_e(side["source_id"])} · page or section: {_e(side["page"] or "not recorded")}</p>'
        f'<pre class="quote">{_e(side["quote"] or "not recorded")}</pre></article>'
    )


def _trace_section(trace: dict) -> str:
    a, b = Decimal(trace["a"]["value"]), Decimal(trace["b"]["value"])
    gap = float(abs(a - b) / abs(a))
    return (
        '<section id="trace"><h2>One conflict, step by step</h2>'
        f"<p>From the recorded run: case <code>{_e(trace['case_id'])}</code>, line item "
        f"<code>{_e(trace['key'])}</code>. The pipeline asked each source for this number and kept the "
        "quote it came from.</p>"
        f'<div class="pair">{_source("Source A: SEC filing", trace["a"])}'
        f'{_source("Source B: internal ledger", trace["b"])}</div>'
        f'<p class="verdict">{_badge("SOURCE_CONFLICT")} The values differ by {gap:.1%} of Source A. '
        f"{_e(VERDICTS['SOURCE_CONFLICT'])}</p>"
        "<p>Until a person resolves it, the answer stays provisional and uses Source A's value: "
        f"<strong>{_e(trace['answer'])}</strong>. FinanceBench's reference answer is "
        f"<strong>{_e(trace['reference'])}</strong>.</p></section>"
    )


def _bar_chart(report: dict) -> str:
    base = report["baseline"]
    metrics = (
        ("Answer accuracy (higher is better)", report["accuracy"], base["accuracy"], "correct", "total"),
        ("Planted errors caught (higher is better)", report["detection"], base["detection"], "detected", "dirty"),
        (
            "False alarms on clean cases (lower is better)",
            report["detection"],
            base["detection"],
            "false_alarms",
            "clean",
        ),
    )
    rows = []
    for title, ours, theirs, part, whole in metrics:
        rows.append(f'<p class="metric-title">{_e(title)}</p>')
        for name, counts, colour in (("Pipeline", ours, PIPELINE), ("Baseline", theirs, BASELINE)):
            share = 100 * counts[part] / counts[whole]
            rows.append(
                f'<div class="bar-row"><span class="who">{name}</span><span class="track">'
                f'<span class="fill" style="width:{share:.1f}%;background:{colour}"></span></span>'
                f'<span class="val">{share:.1f}% ({counts[part]}/{counts[whole]})</span></div>'
            )
    return (
        '<figure id="pipeline-vs-baseline"><figcaption class="sr">Pipeline against single-prompt baseline, '
        f"as a percentage of cases</figcaption>{''.join(rows)}</figure>"
    )


def _divergence_section(report: dict) -> str:
    rows = []
    for kind, meaning in VERDICTS.items():
        scores = report["divergence"]["dirty"][kind]
        rows.append(
            f'<tr><th scope="row">{_badge(kind)}<br><span class="meaning">{_e(meaning)}</span></th>'
            f'<td>{scores["precision"]:.2f}</td><td>{scores["recall"]:.2f}</td>'
            f'<td>{scores["f1"]:.2f}</td><td>{scores["support"]}</td></tr>'
        )
    detection = report["detection"]
    table = (
        "<table><thead><tr><th>Verdict</th><th>Precision</th><th>Recall</th><th>F1</th>"
        f"<th>Support</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )
    return (
        '<section id="divergence"><h2>Classifying the disagreements</h2>'
        "<p>Every reconciled line gets exactly one verdict, decided by code. The dirty split is the "
        f"{detection['dirty']} cases where we planted an error in the ledger on purpose; the clean split "
        f"is the {detection['clean']} where we did not. Scores are on the dirty split.</p>"
        f"{_scroll(table, 'Table: scores by verdict')}</section>"
    )


def _retrieval_section(retrieval: dict, note: str) -> str:
    rows = []
    for key, scores in retrieval["methods"].items():
        if not scores:
            continue
        rows.append(
            f'<tr><th scope="row">{_e(_METHODS[key])}</th>'
            f'<td class="barcell"><span class="bar" style="width:{scores["mrr_at_5"] * 80:.1f}%"></span>'
            f'<span class="value">{scores["mrr_at_5"]:.3f}</span></td>'
            f'<td>{scores["ndcg_at_5"]:.3f}</td><td>{scores["recall_at_5"]:.3f}</td></tr>'
        )
    table = (
        "<table><thead><tr><th>Method</th><th>MRR@5</th><th>NDCG@5</th><th>Recall@5</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )
    terms = "".join(f"<dt>{_e(term)}</dt><dd>{_e(meaning)}</dd>" for term, meaning in _GLOSS)
    return (
        '<section id="retrieval"><h2>Finding the evidence page</h2>'
        f"<p>Every page of each filing is ranked against its question: {retrieval['cases']} cases, "
        f"{retrieval['filings']} filings. Retrieval is measured on its own; the pipeline is handed "
        "the gold pages.</p>"
        f'{_scroll(table, "Table: retrieval scores by method")}'
        f'<p class="caveat">{_e(note)}</p><dl class="gloss">{terms}</dl></section>'
    )


def _models_section(report: dict) -> str:
    rows = []
    for role, by_model in report["models"].items():
        for model, found in by_model.items():
            right = f"{found['correct']}/{len(found['cases'])}" if "correct" in found else "-"
            rows.append(
                f'<tr><th scope="row">{_e(role.capitalize())}</th><td><code>{_e(model)}</code></td>'
                f"<td>{len(found['cases'])}</td><td>{right}</td></tr>"
            )
    table = (
        "<table><thead><tr><th>Role</th><th>Model</th><th>Cases</th><th>Correct</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )
    return f'<section id="models"><h2>Models used</h2>{_scroll(table, "Table: models used")}</section>'


def _limits_section(notes: dict) -> str:
    items = "".join(f"<li>{_e(notes[name])}</li>" for name in ("gold", "rounding", "unscorable"))
    return f'<section id="limits"><h2>Limits</h2><ul>{items}</ul></section>'


def _css() -> str:
    faces = "".join(
        f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:swap;'
        f"src:url(data:font/woff2;base64,{base64.b64encode((FONTS / name).read_bytes()).decode()}) "
        'format("woff2")}'
        for family, weight, name in _FONT_FILES
    )
    return faces + _STYLE


_STYLE = """
:root{--ground:#fff;--panel:#f4f5f7;--rule:#d5d9e0;--control:#8b93a1;--ink:#1b2330;--muted:#566072;
--link:#1f5b80;--steel:#2a6f97;--ochre:#c9a227;--ochre-text:#7a5f00;
--serif:"Source Serif 4",Georgia,serif;--sans:"Source Sans 3",system-ui,sans-serif;
--mono:"Source Code Pro",ui-monospace,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:16px/1.5 var(--sans)}
main,header,footer{max-width:1040px;margin:0 auto;padding:0 24px}
h1,h2,h3,.figure{font-family:var(--serif);font-weight:600;line-height:1.15;margin:0}
h1{font-size:31px;padding-top:40px}h2{font-size:25px;margin:48px 0 12px}h3{font-size:20px}
p{max-width:68ch;margin:8px 0}
a{color:var(--link)}code,pre,.meaning{font-family:var(--mono);font-size:14px}
.meaning{font-family:var(--sans);font-weight:400;color:var(--muted);font-size:13px}
.lead{font-size:20px;margin-top:12px}.meta,.caveat,.hint{color:var(--muted);font-size:13px}.meta{max-width:none}
.frame{border-left:3px solid var(--ink);padding-left:12px;margin:24px 0 0;max-width:80ch}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:24px;margin-top:24px}
.tile{padding-top:12px;border-top:2px solid var(--ink)}
.tile h3{font-size:16px;font-family:var(--sans);color:var(--muted)}
.figure{font-size:48px;font-variant-numeric:tabular-nums;margin:4px 0 8px}
.tile .caveat{border-top:1px solid var(--rule);margin-top:12px;padding-top:8px}
section ul{max-width:68ch;padding-left:20px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:16px 0}
.source{border:1px solid var(--control);border-radius:4px;padding:16px}
.source h3{font-size:16px;font-family:var(--sans)}
.amount{font:600 31px var(--serif);font-variant-numeric:tabular-nums;margin:4px 0}
.where{color:var(--muted);font-size:13px}
.quote{background:var(--panel);border-radius:4px;padding:8px 12px;margin:8px 0 0;overflow-x:auto;
white-space:pre-wrap;overflow-wrap:anywhere}
.verdict{max-width:none}
figure{margin:0;max-width:760px}.sr{position:absolute;left:-9999px}
.metric-title{font-weight:600;margin:20px 0 4px}
.bar-row{display:grid;grid-template-columns:5.5rem minmax(0,1fr) 10rem;gap:8px;align-items:center;margin:6px 0}
.who{font-size:14px}.track{display:block;border-left:1px solid var(--control)}
.fill{display:block;height:24px;border:1px solid var(--ink);min-width:2px}
.val{font-size:14px;font-variant-numeric:tabular-nums}
table{border-collapse:collapse;width:100%;margin:12px 0}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--rule);vertical-align:top;
font-variant-numeric:tabular-nums}
thead th{font-size:13px;color:var(--muted);border-bottom:1px solid var(--control)}
.badge{display:inline-block;border:1px solid;border-radius:4px;padding:1px 8px;font:600 13px var(--mono)}
.barcell{width:42%;white-space:nowrap}.bar{display:inline-block;height:14px;background:var(--steel);
border:1px solid var(--ink);vertical-align:middle;margin-right:8px}
.gloss{max-width:68ch;font-size:14px}.gloss dt{font-weight:600;margin-top:8px}.gloss dd{margin:0;color:var(--muted)}
.scroll{overflow-x:auto}.scroll table{min-width:560px}.scroll:focus-visible{outline:2px solid var(--link)}
.hint{display:none}
footer{margin-top:56px;padding-bottom:40px;color:var(--muted);font-size:13px}
footer p:first-child{border-top:1px solid var(--rule);padding-top:16px;max-width:none}
@media(max-width:600px){.hint{display:block}.pair{grid-template-columns:1fr}
.bar-row{grid-template-columns:5rem minmax(0,1fr)}.val{grid-column:2}}
@media print{*{-webkit-print-color-adjust:exact;print-color-adjust:exact}.tile,.source{break-inside:avoid}}
"""


def build(report: dict, retrieval: dict, trace: dict) -> str:
    notes = caveats(report, retrieval)
    recorded = report["recorded"]
    when = recorded["first"] if recorded["first"] == recorded["last"] else f"{recorded['first']} to {recorded['last']}"
    frame = " ".join(_e(notes[name]) for name in ("synthetic", "models") if name in notes)
    body = f"""<header>
<h1>Agentic Truth Reconciler</h1>
<p class="lead">A reconciliation engine for financial facts. It plans the line items a question
needs, extracts each from two sources with a page-cited verbatim quote, lets code rather than a model
classify every disagreement, and sends real conflicts to a person.</p>
<p class="meta">Recorded run of {_e(report['cases'])} FinanceBench cases, {_e(when)}. Replays offline with no API key.</p>
<p class="frame"><strong>Before the numbers.</strong> {frame}</p>
</header>
<main>
<div class="tiles">{_tiles(report, notes)}</div>
{_trace_section(trace)}
<section id="comparison"><h2>Pipeline against a single prompt</h2>{_bar_chart(report)}</section>
{_divergence_section(report)}
{_retrieval_section(retrieval, notes["stair"])}
{_models_section(report)}
{_limits_section(notes)}
</main>
<footer>
<p><a href="{REPO}">Source code</a> ·
<a href="{REPO}/blob/main/notebooks/architecture_and_eval_walkthrough.ipynb">Walkthrough notebook</a> ·
<a href="{REPO}/blob/main/evals/reports/report.md">Full report</a> ·
<a href="{REPO}/tree/main/docs/adr">Design decisions</a></p>
<p>Questions, evidence and answers are adapted from PatronusAI/financebench (CC BY-NC 4.0), so derived data stays non-commercial.
This project is not affiliated with Patronus AI. Built by Jash Prakash Rana.</p>
</footer>"""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Agentic Truth Reconciler: benchmark results</title>"
        f"<style>{_css()}</style></head><body>{body}</body></html>\n"
    )


def conflict_trace(result, truth: str) -> dict:
    """The first conflict of a replayed result, with both sources' evidence."""
    item = next(i for i in result.items if i.divergence == DivergenceType.SOURCE_CONFLICT)

    def side(claim) -> dict:
        return {
            "source_id": claim.source_id,
            "value": format(claim.value.normalize(), "f"),
            "unit": str(claim.unit),
            "page": claim.page_or_section,
            "quote": claim.evidence_quote,
        }

    source_a, source_b = item.claims
    return {
        "case_id": result.case_id,
        "key": item.key,
        "a": side(source_a),
        "b": side(source_b),
        "answer": f"{result.answer:.4f}",
        "reference": truth,
    }


def replay_trace(case_id: str, truth: str) -> dict:
    """Replay one recorded dirty case offline and return its conflict."""
    cases = json.loads((ROOT / "evals" / "dataset" / "dirty_split.json").read_text(encoding="utf-8"))
    case = Case.model_validate(next(c for c in cases if c["case_id"] == case_id))
    llm = LLM("replay", ROOT / "evals" / "recorded_responses")
    with tempfile.TemporaryDirectory() as scratch:
        result = asyncio.run(run_case(case, llm, load_models(), f"page_{case_id}", Path(scratch)))
    return conflict_trace(result, truth)


def _read(name: str) -> str:
    return (REPORTS / name).read_text(encoding="utf-8")


def main() -> None:
    report, retrieval = json.loads(_read("report.json")), json.loads(_read("retrieval.json"))
    truth = next(c["truth"] for c in report["per_case"] if c["case_id"] == TRACE_CASE)
    text = build(report, retrieval, replay_trace(TRACE_CASE, truth))
    OUT.parent.mkdir(exist_ok=True)
    scratch = OUT.with_suffix(".html.tmp")
    scratch.write_text(text, encoding="utf-8")
    os.replace(scratch, OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text) // 1024} KiB)")


if __name__ == "__main__":
    main()
