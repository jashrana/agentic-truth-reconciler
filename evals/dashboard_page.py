"""Build the single-file interactive dashboard from evals/reports/dashboard.json. No server, no CDN.

uv run python -m evals.dashboard_page

The recorded payload is embedded unchanged; the script reads it and builds the DOM with textContent only,
so text from the models or the dataset can never become markup.
"""

import json
import os

from . import dashboard_data, page

ROOT = page.ROOT
OUT = ROOT / "docs" / "dashboard.html"


def _json(value) -> str:
    """JSON for a script element: '<' is escaped so recorded text can never close the tag."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:16px/1.5 var(--sans)}
header,main,footer{max-width:1120px;margin:0 auto;padding:0 24px}
h1,h2,h3,.figure,.amount{font-family:var(--serif);font-weight:600;line-height:1.15;margin:0}
h1{font-size:31px;padding-top:32px}h2{font-size:25px;margin:24px 0 8px}h3{font-size:20px;margin:24px 0 8px}
h4{font:600 16px var(--sans);margin:24px 0 8px}
p{max-width:68ch;margin:8px 0}a{color:var(--link)}
code,pre,.quote{font-family:var(--mono);font-size:14px}
.lead{font-size:18px}.meta,.muted,.caveat,.where,.status,.count,.scope,.terms{color:var(--muted);font-size:14px}
.meta{max-width:none}.frame{border-top:2px solid var(--ink);padding-top:8px;max-width:80ch}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
[role=tablist]{display:flex;flex-wrap:wrap;gap:0 20px;border-bottom:1px solid var(--rule);margin-top:16px}
[role=tab]{font:600 16px var(--sans);color:var(--muted);background:none;border:0;border-bottom:3px solid transparent;
padding:10px 2px;min-height:44px;margin-bottom:-1px;cursor:pointer}
[role=tab][aria-selected=true]{color:var(--ink);border-bottom-color:var(--ink)}
[role=tabpanel][hidden]{display:none}
.controls{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:end;margin:12px 0}
.controls label,fieldset label{display:grid;gap:4px;font-size:14px;color:var(--muted)}
fieldset{border:0;padding:0;margin:12px 0;display:flex;flex-wrap:wrap;gap:4px 20px}
legend{padding:0;font-size:14px;color:var(--muted);margin-bottom:4px}
fieldset label{display:flex;align-items:center;gap:8px;color:var(--ink);font-size:16px;min-height:44px}
input[type=radio]{width:20px;height:20px;margin:0}
input,select{font:16px var(--sans);color:var(--ink);background:var(--ground);border:1px solid var(--control);
border-radius:4px;padding:8px 10px;min-height:44px;max-width:100%}
.tiles{display:grid;grid-template-columns:repeat(2,1fr);grid-auto-rows:1fr;gap:24px;margin-top:16px}
.tile{border-top:2px solid var(--ink);padding-top:12px;min-width:0;display:flex;flex-direction:column}
.tile h3{font:600 16px var(--sans);color:var(--muted);margin:0}
.group{font-weight:600;margin:16px 0 0}
.figs{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:4px}
.figure{font-size:36px;font-variant-numeric:tabular-nums;margin:2px 0}
.who{display:flex;align-items:center;gap:6px;font-size:14px;margin:8px 0 0}
.swatch{width:12px;height:12px;border:1px solid var(--ink);display:inline-block}
.swatch.pipeline{background:var(--steel)}.swatch.baseline{background:var(--ochre)}
.tile .caveat{border-top:1px solid var(--rule);margin-top:auto;padding-top:8px;max-width:none}.tile .figs{margin-bottom:12px}
figure{margin:16px 0;max-width:760px}svg{display:block;max-width:100%}
svg text{font:14px var(--sans);fill:var(--ink);font-variant-numeric:tabular-nums}
.axis{stroke:var(--control);stroke-width:1}.fill{stroke:var(--ink);stroke-width:1}
.fill.pipeline{fill:var(--steel)}.fill.baseline{fill:var(--ochre)}
.hit:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.readout{min-height:1.5em;font-weight:600}
table{border-collapse:collapse;width:100%;margin:12px 0}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--rule);vertical-align:top;font-variant-numeric:tabular-nums}
thead th{font-size:13px;color:var(--muted);border-bottom:1px solid var(--control)}
.sr{position:absolute;left:-9999px}
.clamp{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;max-width:52ch}
.badge{display:inline-block;border:1px solid;border-radius:4px;padding:1px 8px;font:400 13px var(--sans);overflow-wrap:anywhere}
.badge small{font:400 11px var(--mono);opacity:.85}
.provisional{border-style:dashed;border-color:var(--ink);color:var(--ink)}.provisional svg{display:inline;margin-right:6px}
.tag{display:inline-block;border:1px solid var(--ink);border-radius:4px;padding:0 6px;font-size:13px}
button.link{background:none;border:0;padding:0;font:600 16px var(--sans);color:var(--link);text-decoration:underline;
cursor:pointer;text-align:left;min-height:24px}
button.link[aria-pressed=true]{color:var(--ink);outline:2px solid var(--ink);outline-offset:2px}
.meaning{font-size:13px;color:var(--muted);font-weight:400}
.barcell{width:36%;white-space:nowrap}.bar{display:inline-block;height:14px;background:var(--control);
border:1px solid var(--ink);vertical-align:middle;margin-right:8px}
.note td{padding-top:0}.note .caveat{margin:0}
.gloss{max-width:68ch;font-size:14px}.gloss dt{font-weight:600;margin-top:8px}.gloss dd{margin:0;color:var(--muted)}
.misses{padding-left:20px;max-width:68ch}.misses li{margin:4px 0;overflow-wrap:anywhere}
.item{border-top:1px solid var(--rule);margin-top:16px;padding-top:12px}
.item-head{max-width:none;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:12px 0}
.source{border:1px solid var(--control);border-radius:4px;padding:12px;min-width:0}
.src-title{font-weight:600;margin:0}
.amount{font-size:28px;font-variant-numeric:tabular-nums;margin:4px 0}.amount .unit{font:400 14px var(--sans);color:var(--muted)}
.amount.missing{font-size:20px;color:var(--muted)}
.quote{background:var(--panel);border-radius:4px;padding:8px 12px;margin:8px 0 0;white-space:pre-wrap;overflow-wrap:anywhere}
.plan{max-width:76ch;padding-left:24px}.plan li{margin:4px 0}
.back{display:inline-block;margin-top:16px}
footer{margin-top:48px;padding-bottom:40px;color:var(--muted);font-size:13px}
footer p:first-child{border-top:1px solid var(--rule);padding-top:16px;max-width:none}
@media(max-width:699px){.tiles{grid-template-columns:1fr;grid-auto-rows:auto}}
@media(max-width:600px){header,main,footer{padding:0 16px}
.pair{grid-template-columns:1fr}.barcell{width:auto;white-space:normal}
table,tbody,tr,th,td{display:block;width:auto}thead{position:absolute;left:-9999px}
tr{border-bottom:1px solid var(--rule);padding:8px 0}th,td{border:0;padding:2px 0}
td::before{content:attr(data-label);display:block;color:var(--muted);font-size:13px}
.note td::before{content:none}.clamp{max-width:none}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;animation:none!important}}
"""

_SCRIPT = r"""
"use strict";
const NS = "http://www.w3.org/2000/svg";
const TABS = [
  ["overview", "Overview"],
  ["pipeline", "Our system vs one prompt"],
  ["cases", "Cases"],
  ["retrieval", "Retrieval"],
  ["limits", "Limits"],
];
function load(id) { return JSON.parse(document.getElementById(id).textContent); }
const DATA = load("data"), UI = load("ui");
const LAB = UI.labels;
function cap(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
function lc(t) { return t.toLowerCase(); }

// The one rule for a field the recorded data does not have: null, empty, or the text spelling null.
function notRecorded(v) { return v === null || v === undefined || String(v).trim() === "" || v === "null"; }
function shown(v, fallback) { return notRecorded(v) ? fallback : String(v); }
function unitName(u) { return notRecorded(u) ? "unit not recorded" : UI.units[u] || u; }
function fmt(n) { return n.toLocaleString("en-US", { maximumFractionDigits: 6 }); }
function amount(v) { const n = Number(v); return Number.isNaN(n) ? String(v) : fmt(n); }
function pct(part, whole) { return whole ? (100 * part / whole).toFixed(1) + "%" : "no cases"; }

function groups() { return [...new Set(DATA.cases.map((c) => c.models.planner))].sort(); }
function barRows(f) {
  return DATA.cases.filter((c) => (f.group === "all" || c.models.planner === f.group) && (f.type === "all" || c.error_type === f.type));
}
function accuracy(rows) {
  return { n: rows.length, pipeline: rows.filter((c) => c.correct).length, baseline: rows.filter((c) => c.baseline.correct).length };
}
function accuracyScope(scope) {
  const a = DATA.summary.accuracy, c = a.ceiling;
  if (scope === "same") {
    const s = a.same_model;
    return { n: s.cases, pipeline: s.pipeline_correct, baseline: s.baseline_correct,
      caveat: `A perfect run answers ${c.correct} of ${c.cases} questions correctly, but that is recorded for all ${c.cases} questions only, so it is not shown for these ${s.cases}.` };
  }
  return { n: a.all.cases, pipeline: a.all.pipeline_correct, baseline: a.all.baseline_correct, caveat: DATA.caveats.ceiling };
}
function verdictsOf(c) { return [...new Set(c.items.map((i) => i.verdict).filter((v) => !notRecorded(v)))]; }
function filterCases(f) {
  const q = f.q.trim().toLowerCase();
  return DATA.cases.filter((c) =>
    (f.type === "all" || c.error_type === f.type) &&
    (f.result === "all" || (f.result === "correct") === c.correct) &&
    (f.verdict === "all" || verdictsOf(c).includes(f.verdict)) &&
    (!q || [c.case_id, c.question, ...c.items.map((i) => i.key)].join(" ").toLowerCase().includes(q)));
}
function sortCases(rows, key, dir) {
  const val = { case: (c) => c.case_id, type: (c) => c.error_type, pipeline: (c) => Number(c.correct), baseline: (c) => Number(c.baseline.correct) }[key];
  const sign = dir === "desc" ? -1 : 1;
  return [...rows].sort((a, b) => (val(a) < val(b) ? -1 : val(a) > val(b) ? 1 : 0) * sign || (a.case_id < b.case_id ? -1 : 1));
}
function evidenceStatus(c) {
  if (c.invalid) return `Failed the ${lc(LAB.quote_check)}: the quote was not found in the source.`;
  if (notRecorded(c.value)) return "Not checked: no value was recorded for this claim.";
  if (notRecorded(c.evidence_quote)) return "No quote was recorded.";
  return `${LAB.quote_check} passed ${c.attempts > 1 ? "after one retry" : "on the first try"}: the ${LAB.quote_check_means.replace(/^quote /, "quote was ")}.`;
}
function diffVsA(a, b) {
  if (notRecorded(a.value)) return "The filing (Source A) has no recorded value, so there is nothing to compare.";
  if (notRecorded(b.value)) return "The ledger (Source B) has no recorded value.";
  if (a.unit !== b.unit) return `Not comparable: the filing is in ${unitName(a.unit)} and the ledger in ${unitName(b.unit)}.`;
  const x = Number(a.value), y = Number(b.value);
  if (Number.isNaN(x) || Number.isNaN(y)) return "Not comparable: a value is not a number.";
  if (x === y) return "The ledger equals the filing.";
  const gap = y - x;
  const share = x === 0 ? "" : ` (${Number((100 * Math.abs(gap) / Math.abs(x)).toFixed(1))}%)`;
  return `The ledger is ${fmt(Math.abs(gap))} ${unitName(a.unit)} ${gap > 0 ? "above" : "below"} the filing${share}.`;
}
// Only a confirmed match is "reconciled"; every other verdict uses the filing's value, in the unit the filing recorded.
const VALUE_LABEL = { CONFIRMED_MATCH: "Reconciled value", SOURCE_CONFLICT: "Provisional value (Filing, Source A)", SILENT_OMISSION: "Value used (Filing only, Source A)" };
function valueLine(item) {
  const a = item.claims.find((c) => c.source === "A");
  if (notRecorded(item.value) || !a || notRecorded(a.value)) return null;
  return `${VALUE_LABEL[item.verdict] || "Value used (Filing, Source A)"}: ${amount(a.value)} ${unitName(a.unit)}`;
}
function missed(method) { return DATA.retrieval.per_case.filter((r) => r.gold_rank[method] === null || r.gold_rank[method] === undefined); }
function rankText(r) { return r === null || r === undefined ? "not in the top 5" : "ranked " + r; }
var Logic = { notRecorded, shown, groups, barRows, accuracy, accuracyScope, verdictsOf, filterCases, sortCases, evidenceStatus, diffVsA, valueLine, missed, rankText };

// ---- DOM: every string goes in as text, never as markup ----
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === false || v === null || v === undefined) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat(Infinity).filter((k) => k !== null && k !== undefined && k !== false));
  return el;
}
function s(tag, props, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(props || {})) el.setAttribute(k, v);
  el.append(...kids);
  return el;
}
function badge(kind) { return h("span", { class: "badge v-" + kind }, LAB[kind], " ", h("small", { class: "code" }, kind)); }
function provisional() {
  return h("span", { class: "badge provisional" }, document.getElementById("hourglass").content.firstElementChild.cloneNode(true), LAB.provisional);
}
function td(label, ...kids) { return h("td", { "data-label": label }, kids); }
function field(label, control) { return h("label", {}, label, control); }
function select(options, value, onchange) {
  return h("select", { onchange: (e) => onchange(e.target.value) },
    options.map(([v, label]) => h("option", { value: v, selected: v === value }, label)));
}
function typeOptions() { return [["all", "All cases"], ["planted", cap(LAB.planted)], ["clean", cap(LAB.clean)]]; }
const state = { scope: "all", group: "all", type: "all", q: "", verdict: "all", result: "all", sort: "case", dir: "asc", method: null };
const ui = {};
let current = "overview";

// ---- Overview ----
function figureText(who, cls, big, small) {
  return h("div", {}, h("p", { class: "who" }, cls ? h("span", { class: "swatch " + cls }) : null, who),
    h("p", { class: "figure" }, big), h("p", { class: "count" }, small));
}
function figure(who, cls, part, whole, what) { return figureText(who, cls, pct(part, whole), `${part} of ${whole} ${what}`); }
function tile(title, sections, caveat, note) {
  return h("div", { class: "tile" }, h("h3", {}, title),
    sections.map(([label, figs]) => [label ? h("p", { class: "group" }, label) : null, h("div", { class: "figs" }, figs)]),
    note ? h("p", { class: "scope" }, note) : null, caveat ? h("p", { class: "caveat" }, caveat) : null);
}
function paintTiles() {
  const sc = Logic.accuracyScope(state.scope), d = DATA.summary.detection, g = DATA.summary.grounding, c = DATA.summary.cost_usd;
  const whole = state.scope === "same" ? "Whole run: this is not split by model." : null;
  const right = "questions answered correctly", flagged = "cases without a planted error flagged";
  ui.tiles.replaceChildren(
    tile(`Questions answered correctly, out of ${sc.n}`, [[null, [
      figure(LAB.pipeline, "pipeline", sc.pipeline, sc.n, right), figure(LAB.baseline, "baseline", sc.baseline, sc.n, right)]]], sc.caveat),
    tile("Planted errors", [
      ["Planted errors caught", [figure(LAB.pipeline, "pipeline", d.caught, d.planted, "planted errors caught"), figure(LAB.baseline, "baseline", d.baseline_caught, d.planted, "planted errors caught")]],
      ["False alarms: cases without a planted error that were wrongly flagged (fewer is better)", [figure(LAB.pipeline, "pipeline", d.false_alarms, d.clean, flagged), figure(LAB.baseline, "baseline", d.baseline_false_alarms, d.clean, flagged)]],
    ], DATA.caveats.per_type, whole),
    tile("Estimated cost of the whole run (USD)", [[null, [
      figureText(LAB.pipeline, "pipeline", "$" + c.pipeline.toFixed(3), "USD"), figureText(LAB.baseline, "baseline", "$" + c.baseline.toFixed(3), "USD")]]], DATA.caveats.unpriced, whole),
    tile(LAB.quote_check, [
      ["Quotes found in the source", [figureText("First try", null, (100 * g.first_attempt).toFixed(1) + "%", `of ${g.claims} quotes`), figureText("After one retry", null, (100 * g.after_retry).toFixed(1) + "%", `of ${g.claims} quotes`)]],
      ["Numbers read correctly", [figure("Values", null, g.values_correct, g.values_total, "values read correctly")]],
    ], DATA.caveats.grounding, whole));
}
function buildOverview(panel) {
  const n = DATA.summary.accuracy;
  ui.tiles = h("div", { class: "tiles" });
  const toggle = h("fieldset", {}, h("legend", {}, "Compare accuracy on"),
    [["all", `All ${n.all.cases} questions`], ["same", `Same-model ${n.same_model.cases} questions`]].map(([v, label]) =>
      h("label", {}, h("input", { type: "radio", name: "scope", value: v, checked: v === state.scope, onchange: () => { state.scope = v; paintTiles(); } }), label)));
  panel.append(toggle, ui.tiles,
    h("p", {}, "To see one real disagreement step by step, open case ", h("a", { href: "#cases/" + UI.trace_case }, UI.trace_case), "."));
  paintTiles();
}

// ---- Comparison tab ----
function bar(who, cls, part, whole, what) { return { who, cls, part, whole, text: `${who}: ${part} of ${whole} ${what}` }; }
function barSvg(rows, w) {
  const labelW = 136, valueW = 130, rowH = 32, track = Math.max(40, w - labelW - valueW);
  const svg = s("svg", { width: w, height: rows.length * rowH + 4, viewBox: `0 0 ${w} ${rows.length * rowH + 4}`, role: "group" });
  rows.forEach((r, i) => {
    const y = i * rowH + 4, len = r.whole ? track * r.part / r.whole : 0;
    const g = s("g", { class: "hit", tabindex: "0", role: "img", "aria-label": r.text },
      s("title", {}, r.text), s("text", { x: 0, y: y + 17 }, r.who),
      s("line", { class: "axis", x1: labelW, x2: labelW, y1: y, y2: y + 24 }),
      s("rect", { class: "fill " + r.cls, x: labelW, y, width: Math.max(len, 2), height: 24 }),
      s("text", { x: labelW + len + 8, y: y + 17 }, r.whole ? `${pct(r.part, r.whole)} (${r.part} of ${r.whole})` : "no cases"));
    for (const ev of ["mouseenter", "focus"]) g.addEventListener(ev, () => { ui.readout.textContent = r.text; });
    svg.append(g);
  });
  return svg;
}
function renderChart() {
  const w = Math.min(720, Math.max(280, Math.floor(ui.chart.clientWidth)));
  const a = Logic.accuracy(Logic.barRows(state)), d = DATA.summary.detection;
  const scope = [state.group === "all" ? "all models" : state.group, state.type === "all" ? "all cases" : LAB[state.type]].join(", ");
  const right = "questions answered correctly";
  ui.chart.replaceChildren(
    h("figure", {}, h("h3", {}, "Questions answered correctly"), h("p", { class: "muted" }, `${a.n} questions: ${scope}`),
      barSvg([bar(LAB.pipeline, "pipeline", a.pipeline, a.n, right), bar(LAB.baseline, "baseline", a.baseline, a.n, right)], w),
      state.group === "all" ? h("p", { class: "caveat" }, DATA.caveats.models) : null),
    h("h3", {}, "Planted-error detection"),
    h("p", { class: "scope" }, `Whole run. The filters do not apply: the ${lc(LAB.baseline)}'s verdicts were not recorded per case.`),
    h("figure", {}, h("h4", {}, "Planted errors caught (higher is better)"),
      barSvg([bar(LAB.pipeline, "pipeline", d.caught, d.planted, "planted errors caught"), bar(LAB.baseline, "baseline", d.baseline_caught, d.planted, "planted errors caught")], w)),
    h("figure", {}, h("h4", {}, "False alarms on cases without a planted error (lower is better)"),
      barSvg([bar(LAB.pipeline, "pipeline", d.false_alarms, d.clean, "cases without a planted error flagged"), bar(LAB.baseline, "baseline", d.baseline_false_alarms, d.clean, "cases without a planted error flagged")], w)),
    h("p", { class: "caveat" }, DATA.caveats.synthetic + " " + DATA.caveats.per_type));
}
function buildPipeline(panel) {
  ui.chart = h("div", {});
  ui.readout = h("p", { class: "readout", "aria-live": "polite" }, "Hover or focus a bar for its counts.");
  const redo = (key) => (v) => { state[key] = v; renderChart(); };
  panel.append(
    h("div", { class: "controls" },
      field("Model group", select([["all", "All models"], ...Logic.groups().map((g) => [g, g])], state.group, redo("group"))),
      field("Show", select(typeOptions(), state.type, redo("type")))),
    ui.readout, ui.chart);
}

// ---- Cases ----
function resultText(ok) { return ok ? "Correct" : "Wrong"; }
function caseRow(c) {
  return h("tr", {}, h("th", { scope: "row" }, h("a", { href: "#cases/" + c.case_id }, c.case_id)),
    td("Question", h("span", { class: "clamp" }, c.question)), td("Planted error?", c.error_type === "planted" ? "Yes" : "No"),
    td("Reference answer", shown(c.truth, "not recorded")),
    td(LAB.pipeline, shown(c.answer, "not recorded"), " · ", resultText(c.correct), c.provisional ? [" ", provisional()] : null),
    td(LAB.baseline, shown(c.baseline.answer, "not recorded"), " · ", resultText(c.baseline.correct)),
    td("Verdicts", Logic.verdictsOf(c).map((v) => [badge(v), " "])));
}
function renderRows() {
  const rows = Logic.sortCases(Logic.filterCases(state), state.sort, state.dir);
  ui.count.textContent = `Showing ${rows.length} of ${DATA.cases.length} cases`;
  ui.rows.replaceChildren(...(rows.length ? rows.map(caseRow) : [h("tr", {}, h("td", { colspan: 7 }, "No case matches these filters."))]));
}
function sourceView(title, c) {
  if (!c) return h("article", { class: "source" }, h("p", { class: "src-title" }, title), h("p", { class: "muted" }, "No claim was recorded for this source."));
  return h("article", { class: "source" }, h("p", { class: "src-title" }, title),
    notRecorded(c.value) ? h("p", { class: "amount missing" }, "value not recorded")
      : h("p", { class: "amount" }, amount(c.value), " ", h("span", { class: "unit" }, unitName(c.unit))),
    h("p", { class: "where" }, `${shown(c.source_id, "source not recorded")} · page or section: ${shown(c.page_or_section, "not recorded")}`),
    h("p", { class: "where" }, `Label: ${shown(c.source_label, "not recorded")} · period: ${shown(c.fiscal_period, "not recorded")}`),
    notRecorded(c.evidence_quote) ? h("p", { class: "muted" }, "No quote recorded.") : h("pre", { class: "quote" }, c.evidence_quote),
    h("p", { class: "status" }, Logic.evidenceStatus(c)));
}
function itemView(item) {
  const a = item.claims.find((c) => c.source === "A"), b = item.claims.find((c) => c.source === "B");
  return h("div", { class: "item" },
    h("p", { class: "item-head" }, h("code", {}, item.key),
      notRecorded(item.verdict) ? "No verdict" : [badge(item.verdict), UI.verdicts[item.verdict]]),
    Logic.valueLine(item) ? h("p", {}, Logic.valueLine(item)) : null,
    h("div", { class: "pair" }, sourceView(LAB.source_a, a), sourceView(LAB.source_b, b)),
    h("p", {}, h("strong", {}, "Compared with the filing. "), a && b ? Logic.diffVsA(a, b) : "One source has no claim, so there is nothing to compare."));
}
function caseView(c) {
  const plan = c.plan;
  return h("article", {},
    h("a", { class: "back", href: "#cases" }, "Back to all cases"),
    h("h3", { id: "case-title", tabindex: "-1" }, c.case_id),
    h("p", {}, c.question),
    h("p", { class: "muted" }, `${cap(LAB[c.error_type])} · model used by ${lc(LAB.pipeline)}: ${shown(c.models.planner, "not recorded")} · model used by the ${lc(LAB.baseline)}: ${shown(c.models.baseline, "not recorded")}`),
    h("h4", {}, `Plan: what ${lc(LAB.pipeline)} decided to look up`),
    h("ol", { class: "plan" }, plan.items.map((i) => h("li", {}, h("code", {}, i.key), " ",
      [i.concept, i.fiscal_period, i.description].map((v) => shown(v, "")).filter(Boolean).join(" · ")))),
    h("p", {}, "Formula: ", h("code", {}, shown(plan.formula, "not recorded")), `, answer in ${unitName(plan.answer_unit)}.`),
    h("h4", {}, "Evidence"),
    c.items.map(itemView),
    h("h4", {}, "Answer"),
    h("p", {}, `${LAB.pipeline}'s answer: `, h("strong", {}, shown(c.answer, "not recorded")), ` (${resultText(c.correct)}) `,
      c.provisional ? provisional() : null),
    h("p", {}, "Reference answer: ", h("strong", {}, shown(c.truth, "not recorded"))),
    h("p", {}, `${LAB.baseline}'s answer: `, h("strong", {}, shown(c.baseline.answer, "not recorded")), ` (${resultText(c.baseline.correct)})`));
}
function showCase(c, moved) {
  ui.list.hidden = Boolean(c);
  ui.detail.hidden = !c;
  if (!c) return;
  ui.detail.replaceChildren(caseView(c));
  window.scrollTo(0, 0);
  if (moved) document.getElementById("case-title").focus();
}
function buildCases(panel) {
  ui.count = h("p", { class: "muted", "aria-live": "polite" });
  ui.rows = h("tbody", {});
  const redo = (key) => (v) => { state[key] = v; renderRows(); };
  const verdicts = Object.keys(UI.verdicts);
  ui.list = h("div", {},
    h("div", { class: "controls" },
      field("Search", h("input", { type: "search", placeholder: "Case id, question or line item", oninput: (e) => { state.q = e.target.value; renderRows(); } })),
      field("Verdict", select([["all", "All"], ...verdicts.map((v) => [v, LAB[v]])], state.verdict, redo("verdict"))),
      field("Result", select([["all", "All"], ["correct", "Correct"], ["wrong", "Wrong"]], state.result, redo("result"))),
      field("Show", select(typeOptions(), state.type, redo("type"))),
      field("Sort by", select([["case", "Case id"], ["type", "Planted error"], ["pipeline", `${LAB.pipeline} result`], ["baseline", `${LAB.baseline} result`]], state.sort, redo("sort"))),
      field("Order", select([["asc", "Ascending"], ["desc", "Descending"]], state.dir, redo("dir")))),
    ui.count,
    h("table", {}, h("caption", { class: "sr" }, "All recorded cases"),
      h("thead", {}, h("tr", {}, ["Case", "Question", "Planted error?", "Reference answer", LAB.pipeline, LAB.baseline, "Verdicts"].map((t) => h("th", { scope: "col" }, t)))),
      ui.rows));
  ui.detail = h("div", { hidden: true });
  panel.append(ui.list, ui.detail);
  renderRows();
}

// ---- Retrieval ----
function renderMisses() {
  const m = state.method;
  for (const b of document.querySelectorAll("button[data-method]")) b.setAttribute("aria-pressed", String(b.dataset.method === m));
  if (!m) { ui.misses.replaceChildren(h("p", { class: "muted" }, "Select a method to list the cases it missed.")); return; }
  const list = Logic.missed(m);
  ui.misses.replaceChildren(
    h("h3", {}, `${UI.methods[m].name}: missed ${list.length} of ${DATA.retrieval.per_case.length} questions`),
    h("p", { class: "muted" }, "Missed means the evidence page is not among the top 5 results. Only the top 5 are recorded."),
    h("ul", { class: "misses" }, list.map((r) => h("li", {}, h("a", { href: "#cases/" + r.case_id }, r.case_id),
      ` · evidence ${r.gold_pages.length > 1 ? "pages" : "page"} ${r.gold_pages.join(", ")} · ${Logic.rankText(r.gold_rank[m])}`))));
}
function buildRetrieval(panel) {
  const ranked = Object.entries(DATA.retrieval.methods).filter(([, v]) => v).sort((x, y) => y[1].mrr_at_5 - x[1].mrr_at_5);
  const rows = ranked.flatMap(([key, v]) => {
    const meta = UI.methods[key];
    const barCell = td(LAB.mrr_at_5, h("span", { class: "bar", style: `width:${(v.mrr_at_5 * 80).toFixed(1)}%` }), v.mrr_at_5.toFixed(3));
    barCell.className = "barcell";
    const row = h("tr", {},
      h("th", { scope: "row" },
        h("button", { class: "link", "data-method": key, "aria-pressed": "false", onclick: () => { state.method = state.method === key ? null : key; renderMisses(); } }, meta.name),
        key === UI.upper_bound ? [" ", h("span", { class: "tag" }, "best case, not typical")] : null, h("br"), h("span", { class: "meaning" }, meta.meaning)),
      barCell, td(LAB.ndcg_at_5, v.ndcg_at_5.toFixed(3)), td(LAB.recall_at_5, v.recall_at_5.toFixed(3)));
    // the caveat sits right under the score it qualifies
    return key === UI.upper_bound ? [row, h("tr", { class: "note" }, h("td", { colspan: 4 }, h("p", { class: "caveat" }, DATA.caveats.stair)))] : [row];
  });
  ui.misses = h("div", { "aria-live": "polite" });
  panel.append(
    h("p", {}, `For each of the ${DATA.retrieval.per_case.length} questions, every page of the company's filing is ranked by how likely it holds the answer. This step is measured on its own; ${lc(LAB.pipeline)} is handed the evidence pages directly.`),
    h("table", {}, h("caption", { class: "sr" }, "Retrieval scores by method"),
      h("thead", {}, h("tr", {}, ["Method", LAB.mrr_at_5, LAB.ndcg_at_5, LAB.recall_at_5].map((t) => h("th", { scope: "col" }, t)))), h("tbody", {}, rows)),
    h("dl", { class: "gloss" }, UI.gloss.flatMap(([term, meaning]) => [h("dt", {}, term), h("dd", {}, meaning)])),
    ui.misses);
  renderMisses();
}

// ---- Limits ----
function buildLimits(panel) {
  panel.append(h("ul", { class: "misses" }, ["gold", "rounding", "unscorable"].map((k) => h("li", {}, DATA.caveats[k]))));
}

// ---- Tabs and routing ----
function selectTab(id) {
  current = id;
  for (const [t] of TABS) {
    const on = t === id, tab = document.getElementById("tab-" + t);
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
    document.getElementById("panel-" + t).hidden = !on;
  }
  if (id === "pipeline") renderChart();
}
function route(moved) {
  const [tab, arg] = decodeURIComponent(location.hash.slice(1)).split("/");
  const id = TABS.some(([t]) => t === tab) ? tab : "overview";
  selectTab(id);
  if (id === "cases") showCase(DATA.cases.find((c) => c.case_id === arg), moved);
}
function init() {
  const tabs = document.getElementById("tabs"), panels = document.getElementById("panels");
  document.getElementById("frame").append(h("strong", {}, "Before the numbers. "), DATA.caveats.synthetic + " " + DATA.caveats.models);
  const builders = { overview: buildOverview, pipeline: buildPipeline, cases: buildCases, retrieval: buildRetrieval, limits: buildLimits };
  for (const [id, label] of TABS) {
    tabs.append(h("button", { role: "tab", id: "tab-" + id, "aria-controls": "panel-" + id, "aria-selected": "false", tabindex: "-1", onclick: () => { location.hash = id; } }, label));
    const panel = h("section", { role: "tabpanel", id: "panel-" + id, "aria-labelledby": "tab-" + id, tabindex: "0", hidden: true }, h("h2", {}, label));
    builders[id](panel);
    panels.append(panel);
  }
  tabs.addEventListener("keydown", (e) => {
    const i = TABS.findIndex(([t]) => t === current);
    const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: TABS.length - 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    const next = TABS[(to + TABS.length) % TABS.length][0];
    location.hash = next;
    document.getElementById("tab-" + next).focus();
  });
  // A bare #fragment inside a srcdoc iframe resolves against the parent page's URL, so set the hash ourselves.
  document.addEventListener("click", (e) => {
    const link = e.target.closest('a[href^="#"]');
    if (!link) return;
    e.preventDefault();
    location.hash = link.getAttribute("href").slice(1);
  });
  window.addEventListener("hashchange", () => route(true));
  window.addEventListener("resize", () => { if (current === "pipeline") renderChart(); });
  route(false);
}
if (document.body) init();
"""


def build(payload: dict) -> str:
    ui = {
        "labels": page.LABELS,
        "verdicts": page.VERDICTS,
        "methods": {key: {"name": name, "meaning": meaning} for key, (name, meaning) in page._METHODS.items()},
        "upper_bound": page.UPPER_BOUND,
        "units": page._UNITS,
        "gloss": [list(pair) for pair in page._GLOSS],
        "trace_case": page.TRACE_CASE,
    }
    colours = "".join(
        f".v-{kind}{{color:{text};background:{tint};border-color:{text}}}" for kind, (text, tint) in page._COLOURS.items()
    )
    css = page.fonts_css() + page.TOKENS + _STYLE + colours
    cases = len(payload["cases"])
    description = (
        f"Interactive view of the recorded run of a system that checks financial facts against two sources, on "
        f"{cases} FinanceBench questions: accuracy, planted-error detection, every case with its evidence, and retrieval."
    )
    body = f"""<header>
<h1>Agentic Truth Reconciler: results dashboard</h1>
<p class="lead">Explore the recorded run. Every number sits beside the caveat that changes how to read it.</p>
<p class="meta">Recorded run of {cases} FinanceBench questions. Replays offline with no API key.
<a href="https://jashrana.github.io/agentic-truth-reconciler/" target="_blank" rel="noopener">Static results page</a></p>
<p class="terms"><strong>Terms.</strong> A case is one FinanceBench question. {page._e(page.LABELS['pipeline'])} is the engine
that checks two sources. {page._e(page.LABELS['baseline'])} is {page._e(page.LABELS['baseline_means'])}.
{page._e(page.LABELS['quote_check'])} means {page._e(page.LABELS['quote_check_means'])}.</p>
<p class="frame" id="frame"></p>
</header>
<noscript><p class="frame">This dashboard needs JavaScript. The static results page, index.html, has the same results.</p></noscript>
<main>
<div role="tablist" id="tabs" aria-label="Dashboard views"></div>
<div id="panels"></div>
</main>
<footer>
<p><a href="{page.REPO}">Source code</a> · <a href="{page.REPO}/blob/main/evals/reports/report.md">Full report</a> ·
<a href="{page.REPO}/tree/main/docs/adr">Design decisions</a></p>
<p>Questions, evidence and answers are adapted from PatronusAI/financebench (CC BY-NC 4.0), so derived data stays non-commercial.
This project is not affiliated with Patronus AI. Built by Jash Prakash Rana.</p>
</footer>
<template id="hourglass">{page.HOURGLASS}</template>
<script type="application/json" id="data">{_json(payload)}</script>
<script type="application/json" id="ui">{_json(ui)}</script>
<script>{_SCRIPT}</script>"""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="color-scheme" content="light">'
        f'<meta name="description" content="{page._e(description)}">'
        '<link rel="icon" href="data:,">'
        "<title>Agentic Truth Reconciler: results dashboard</title>"
        f"<style>{css}</style></head><body>{body}</body></html>\n"
    )


def main() -> None:
    payload = json.loads(dashboard_data.OUT.read_text(encoding="utf-8"))
    text = build(payload)
    OUT.parent.mkdir(exist_ok=True)
    scratch = OUT.with_suffix(".html.tmp")
    scratch.write_text(text, encoding="utf-8")
    os.replace(scratch, OUT)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text) // 1024} KiB)")


if __name__ == "__main__":
    main()
