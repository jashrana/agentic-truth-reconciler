"""Build the single-file results page from the recorded reports. No server, no CDN, no script.

uv run python -m evals.page
"""

import base64
import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "evals" / "reports"
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "docs" / "index.html"
REPO = "https://github.com/jashrana/agentic-truth-reconciler"

# name -> (meaning, text colour, tint). Colour carries a verdict and nothing else.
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
_FONT_FILES = (
    ("Source Serif 4", 600, "source-serif-4-latin-600-normal.woff2"),
    ("Source Sans 3", 400, "source-sans-3-latin-400-normal.woff2"),
    ("Source Sans 3", 600, "source-sans-3-latin-600-normal.woff2"),
    ("Source Code Pro", 400, "source-code-pro-latin-400-normal.woff2"),
)
PIPELINE, BASELINE, INK = "#2a6f97", "#c9a227", "#1b2330"


def _e(value) -> str:
    return html.escape(str(value), quote=True)


def _inline(text: str) -> str:
    """Escape report text, then allow the two marks the report uses: **bold** and `code`."""
    text = _e(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def _sections(markdown: str) -> dict[str, str]:
    parts = re.split(r"^## (.+)$", markdown, flags=re.MULTILINE)
    return {heading.strip(): body.strip() for heading, body in zip(parts[1::2], parts[2::2])}


def _paragraph(body: str, start: str) -> str | None:
    return next((p for p in body.split("\n\n") if p.strip().startswith(start)), None)


def caveats(report_md: str) -> dict:
    """The caveats the report itself prints, so the page and the report cannot disagree."""
    sections = _sections(report_md)
    first = sections.get("Read this first", "")
    ceiling = re.search(r"ceiling for a perfect run on all \d+ is (\d+)%", first)
    return {
        "read_first": [line[2:] for line in first.splitlines() if line.startswith("- ")],
        "model_change": _paragraph(sections.get("Models used", ""), "The planner and baseline model changed"),
        "retrieval": _paragraph(sections.get("Retrieval", ""), "The table-of-contents method"),
        "ceiling": ceiling and ceiling[1],
    }


def _fraction(counts: dict, part: str, whole: str) -> str:
    return f"{counts[part]}/{counts[whole]}"


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%"


def _scroll(content: str, label: str) -> str:
    """Keep a wide table or chart readable on a phone by scrolling it, not the page."""
    return f'<div class="scroll" tabindex="0" role="region" aria-label="{_e(label)}">{content}</div>'


def _tile(key: str, label: str, figure: str, details: list[str], caveat: str) -> str:
    lines = "".join(f"<p>{line}</p>" for line in details)
    return (
        f'<article class="tile" id="{key}"><h3>{label}</h3><p class="figure">{figure}</p>'
        f'{lines}<p class="caveat">{caveat}</p></article>'
    )


def _tiles(report: dict, retrieval: dict, notes: dict) -> str:
    accuracy, base = report["accuracy"], report["baseline"]
    found, single = report["detection"], base["detection"]
    ground, perf = report["grounding"], report["performance"]
    supports = [s["support"] for kind, s in report["divergence"]["dirty"].items() if kind != "CONFIRMED_MATCH"]
    first = ["The second source is a synthetic ledger."]
    if notes["model_change"]:
        first.append("The planner and baseline model changed part-way through the run.")
    if notes["ceiling"]:
        first.append(f"The ceiling for a perfect run is {notes['ceiling']}%.")
    calls = retrieval["toc_calls"]["recorded"]
    return "".join(
        [
            _tile(
                "accuracy",
                "Answer accuracy",
                _fraction(accuracy, "correct", "total"),
                [
                    f"{_percent(accuracy['correct'], accuracy['total'])} of cases answered correctly",
                    (
                        f"Single-prompt baseline: {_fraction(base['accuracy'], 'correct', 'total')} "
                        f"({_percent(base['accuracy']['correct'], base['accuracy']['total'])})"
                    ),
                ],
                " ".join(first),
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
                f"Errors are planted by code, {min(supports)}-{max(supports)} cases per type. "
                "One miss moves recall by more than 10 points.",
            ),
            _tile(
                "cost",
                "Cost at list price",
                f"${perf['cost_usd']:.2f}",
                [f"${perf['cost_usd']:.2f} pipeline, ${base['cost_usd']:.2f} baseline"],
                f"{calls} table-of-contents retrieval calls are not priced in either figure.",
            ),
            _tile(
                "grounding",
                "Quote grounding",
                f"{ground['first_attempt']:.1%}",
                [
                    "of quotes found verbatim in the source on the first try",
                    f"{ground['after_retry']:.1%} after one retry ({ground['claims']} claims)",
                ],
                "Grounding checks that the quote is in the source. Whether the value was read "
                f"correctly is scored separately: {_fraction(report['extraction'], 'correct', 'total')} claims.",
            ),
        ]
    )


def _bar_chart(report: dict) -> str:
    base = report["baseline"]
    metrics = (
        ("Answer accuracy (higher is better)", report["accuracy"], base["accuracy"], "correct", "total"),
        ("Planted errors caught (higher is better)", report["detection"], base["detection"], "detected", "dirty"),
        ("False alarms on clean cases (lower is better)", report["detection"], base["detection"], "false_alarms", "clean"),
    )
    width, scale, top = 760, 520, 28
    body = []
    for tick in (0, 25, 50, 75, 100):
        x = tick / 100 * scale
        body.append(f'<line x1="{x}" x2="{x}" y1="{top - 8}" y2="{top + 3 * 104 - 14}" class="grid"/>')
        body.append(f'<text x="{x}" y="{top + 3 * 104}" class="tick" text-anchor="{"start" if tick == 0 else "middle"}">{tick}%</text>')
    for i, (title, ours, theirs, part, whole) in enumerate(metrics):
        y = top + i * 104
        body.append(f'<text x="0" y="{y}" class="metric">{_e(title)}</text>')
        for j, (name, counts, colour) in enumerate((("Pipeline", ours, PIPELINE), ("Baseline", theirs, BASELINE))):
            share = 100 * counts[part] / counts[whole]
            bar_y = y + 10 + j * 32
            body.append(
                f'<rect x="0" y="{bar_y}" width="{max(share / 100 * scale, 1):.1f}" height="24" '
                f'fill="{colour}" stroke="{INK}" stroke-width="1"/>'
            )
            body.append(
                f'<text x="{share / 100 * scale + 8:.1f}" y="{bar_y + 17}" class="label">'
                f"{name} {share:.1f}% ({counts[part]}/{counts[whole]})</text>"
            )
    return (
        f'<svg id="pipeline-vs-baseline" viewBox="0 0 {width} {top + 3 * 104 + 12}" role="img" '
        'aria-labelledby="pvb-title"><title id="pvb-title">Pipeline against single-prompt baseline, '
        "as a percentage of cases</title>" + "".join(body) + "</svg>"
    )


def _divergence_table(report: dict) -> str:
    rows = []
    for kind, meaning in VERDICTS.items():
        scores = report["divergence"]["dirty"][kind]
        text, tint = _COLOURS[kind]
        rows.append(
            f'<tr><th scope="row"><span class="badge" style="color:{text};background:{tint};'
            f'border-color:{text}">{kind}</span><br><span class="meaning">{_e(meaning)}</span></th>'
            f'<td>{scores["precision"]:.2f}</td><td>{scores["recall"]:.2f}</td>'
            f'<td>{scores["f1"]:.2f}</td><td>{scores["support"]}</td></tr>'
        )
    return (
        "<table><thead><tr><th>Verdict</th><th>Precision</th><th>Recall</th><th>F1</th>"
        f"<th>Support</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def _retrieval_section(retrieval: dict, note: str | None) -> str:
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
    caveat = f'<p class="caveat">{_inline(note)}</p>' if note else ""
    return (
        '<section id="retrieval"><h2>Finding the evidence page</h2>'
        f"<p>Every page of each filing is ranked against its question: {retrieval['cases']} cases, "
        f"{retrieval['filings']} filings. Retrieval is measured on its own; the pipeline is handed "
        "the gold pages.</p>"
        + _scroll(
            "<table><thead><tr><th>Method</th><th>MRR@5</th><th>NDCG@5</th><th>Recall@5</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>",
            "Table: retrieval scores by method",
        )
        + f"{caveat}</section>"
    )


def _models_section(report: dict, warning: str | None) -> str:
    rows = []
    for role, by_model in report["models"].items():
        for model, found in by_model.items():
            right = f"{found['correct']}/{len(found['cases'])}" if "correct" in found else "-"
            rows.append(
                f"<tr><th scope=\"row\">{_e(role.capitalize())}</th><td><code>{_e(model)}</code></td>"
                f"<td>{len(found['cases'])}</td><td>{right}</td></tr>"
            )
    notice = f'<p class="caveat">{_inline(warning)}</p>' if warning else ""
    return (
        '<section id="models"><h2>Models used</h2>'
        + _scroll(
            "<table><thead><tr><th>Role</th><th>Model</th><th>Cases</th><th>Correct</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>",
            "Table: models used",
        )
        + f"{notice}</section>"
    )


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
a{color:var(--link)}code,.meaning{font-family:var(--mono);font-size:14px}
.meaning{font-family:var(--sans);font-weight:400;color:var(--muted);font-size:13px}
.lead{font-size:20px;margin-top:12px}.meta,.caveat{color:var(--muted);font-size:13px}.meta{max-width:none}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin-top:24px}
.tile{border:1px solid var(--control);border-radius:4px;padding:16px;background:var(--panel)}
.tile h3{font-size:16px;font-family:var(--sans);color:var(--muted)}
.figure{font-size:48px;font-variant-numeric:tabular-nums;margin:4px 0 8px}
.tile .caveat{border-top:1px solid var(--rule);margin-top:12px;padding-top:8px}
section ul{max-width:68ch;padding-left:20px}
table{border-collapse:collapse;width:100%;margin:12px 0}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--rule);vertical-align:top;
font-variant-numeric:tabular-nums}
thead th{font-size:13px;color:var(--muted);border-bottom:1px solid var(--control)}
.badge{display:inline-block;border:1px solid;border-radius:4px;padding:1px 8px;font:600 13px var(--mono)}
.barcell{width:42%;white-space:nowrap}.bar{display:inline-block;height:14px;background:var(--steel);
border:1px solid var(--ink);vertical-align:middle;margin-right:8px}
svg{width:100%;height:auto;max-width:760px;min-width:640px}
.scroll{overflow-x:auto}.scroll table{min-width:560px}.scroll:focus-visible{outline:2px solid var(--link)}svg text{font-family:var(--sans);fill:var(--ink);font-size:14px}
svg .label{paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
svg .metric{font-weight:600}svg .tick{fill:var(--muted);font-size:12px}svg .grid{stroke:var(--rule)}
footer{margin-top:56px;padding-bottom:40px;color:var(--muted);font-size:13px}
footer p:first-child{border-top:1px solid var(--rule);padding-top:16px;max-width:none}
@media print{*{-webkit-print-color-adjust:exact;print-color-adjust:exact}.tile{break-inside:avoid}}
"""


def build(report: dict, retrieval: dict, report_md: str) -> str:
    notes = caveats(report_md)
    recorded = report["recorded"]
    when = recorded["first"] if recorded["first"] == recorded["last"] else f"{recorded['first']} to {recorded['last']}"
    read_first = "".join(f"<li>{_inline(item)}</li>" for item in notes["read_first"])
    read_first = f'<section id="read-first"><h2>Read this first</h2><ul>{read_first}</ul></section>' if read_first else ""
    body = f"""<header>
<h1>Agentic Truth Reconciler</h1>
<p class="lead">A reconciliation engine for financial facts. It plans the line items a question
needs, extracts each from two sources with a page-cited verbatim quote, lets code rather than a model
classify every disagreement, and sends real conflicts to a person.</p>
<p class="meta">Recorded run of {_e(report['cases'])} FinanceBench cases, {_e(when)}. Replays offline with no API key.</p>
</header>
<main>
<div class="tiles">{_tiles(report, retrieval, notes)}</div>
{read_first}
{_models_section(report, notes["model_change"])}
<section id="comparison"><h2>Pipeline against a single prompt</h2>{_scroll(_bar_chart(report), "Chart: pipeline against baseline")}</section>
<section id="divergence"><h2>Classifying the disagreements</h2>
<p>Every reconciled line gets exactly one verdict, decided by code. Scores are on the dirty split.</p>
{_scroll(_divergence_table(report), "Table: scores by verdict")}</section>
{_retrieval_section(retrieval, notes["retrieval"])}
</main>
<footer>
<p><a href="{REPO}">Source code</a> ·
<a href="{REPO}/blob/main/notebooks/architecture_and_eval_walkthrough.ipynb">Walkthrough notebook</a> ·
<a href="{REPO}/blob/main/evals/reports/report.md">Full report</a> ·
<a href="{REPO}/tree/main/docs/adr">Design decisions</a></p>
<p>Questions, evidence and answers are adapted from PatronusAI/financebench (CC BY-NC 4.0), so derived data stays non-commercial.
The second source is a synthetic ledger. This project is not affiliated with Patronus AI. Built by Jash Prakash Rana.</p>
</footer>"""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Agentic Truth Reconciler: benchmark results</title>"
        f"<style>{_css()}</style></head><body>{body}</body></html>\n"
    )


def _read(name: str) -> str:
    return (REPORTS / name).read_text(encoding="utf-8")


def main() -> None:
    text = build(
        json.loads(_read("report.json")), json.loads(_read("retrieval.json")), _read("report.md")
    )
    OUT.parent.mkdir(exist_ok=True)
    scratch = OUT.with_suffix(".html.tmp")
    scratch.write_text(text, encoding="utf-8")
    os.replace(scratch, OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text) // 1024} KiB)")


if __name__ == "__main__":
    main()
