"""Scores for a benchmark run and the Markdown report. Gold is read here and nowhere earlier."""

from collections import Counter
from decimal import Decimal
from statistics import quantiles

from agentic_truth_reconciler.agents.classifier import normalize_label, normalize_period
from agentic_truth_reconciler.formula import answer_matches
from agentic_truth_reconciler.models import DivergenceType, Unit, to_base

# model ID -> (input, output) list price in USD per 1M tokens, paid tier, output including
# thinking tokens. From https://ai.google.dev/gemini-api/docs/pricing on 2026-12-12; the
# 3.8 Flash rates are listed as doubling on 2027-01-01.
PRICES: dict[str, tuple[Decimal, Decimal]] = {
    "google:gemini-3.8-flash": (Decimal("0.75"), Decimal("3.75")),
    "google:gemini-3.5-flash-lite": (Decimal("0.30"), Decimal("2.50")),
}
STAGES = ("EXTRACTION_ERROR", "RECONCILIATION_ERROR", "FORMULA_ERROR")
RETRIEVERS = {
    "flat_bm25": "Flat BM25, raw question",
    "helix_dense": "HelixDB dense vector",
    "helix_hybrid": "HelixDB hybrid (vector + BM25)",
    "stair_toc": "STAIR-inspired table-of-contents selection",
}


def _ratio(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def prf(expected: dict, predicted: dict) -> dict[str, dict]:
    """Precision, recall, F1 and support per divergence type, over the keys gold labels."""
    scores = {}
    for kind in DivergenceType:
        support = sum(value == kind for value in expected.values())
        raised = sum(predicted.get(key) == kind for key in expected)
        hits = sum(value == kind and predicted.get(key) == kind for key, value in expected.items())
        scores[kind] = {
            "precision": _ratio(hits, raised),
            "recall": _ratio(hits, support),
            "f1": _ratio(2 * hits, support + raised),
            "support": support,
        }
    return scores


def _gold_value(row: dict) -> Decimal:
    return to_base(Decimal(row["value"]), Unit(row["unit"]))


def _claim_matches(claim, row: dict | None) -> bool:
    if claim.invalid:
        return False
    if row is None:
        return claim.value is None
    if claim.value is None or claim.unit is None:
        return False
    return to_base(claim.value, claim.unit) == _gold_value(row)


def _misread_wording(claim, row: dict | None) -> bool:
    """A label or period read differently from the source, which can fake a drift."""
    if row is None:
        return False
    pairs = (
        (claim.source_label, row["label"], normalize_label),
        (claim.fiscal_period, row["fiscal_period"], normalize_period),
    )
    return any(said is not None and norm(said) != norm(true) for said, true, norm in pairs)


def attribute(result, gold_case: dict) -> str | None:
    """The first stage that failed the case, or None."""
    items = {item.key: item for item in result.items}
    if not items:
        planned = any(call.role == "planner" for call in result.telemetry)
        return "EXTRACTION_ERROR" if planned else "FORMULA_ERROR"
    if set(gold_case["items"]) - set(items):
        return "FORMULA_ERROR"
    pairs = [(items[key], gold) for key, gold in gold_case["items"].items()]
    for item, gold in pairs:
        claims = zip("AB", item.claims, strict=True)
        if not all(_claim_matches(claim, gold[side]) for side, claim in claims):
            return "EXTRACTION_ERROR"
    for item, gold in pairs:
        if item.divergence != gold["expected_divergence"] or item.value != _gold_value(gold["A"]):
            claims = zip("AB", item.claims, strict=True)
            misread = any(_misread_wording(claim, gold[side]) for side, claim in claims)
            return "EXTRACTION_ERROR" if misread else "RECONCILIATION_ERROR"
    if not answer_matches(result.answer, gold_case["answer"]):
        return "FORMULA_ERROR"
    return None


def _seconds(result) -> tuple[float, float]:
    """(every call in sequence, planner plus the slowest source) for one case."""
    planner, sources = 0, Counter()
    for call in result.telemetry:
        if call.role == "planner":
            planner += call.latency_s
        else:
            sources[call.source_id] += call.latency_s
    return planner + sum(sources.values()), planner + max(sources.values(), default=0)


def speedup(results) -> tuple[float, float]:
    """(sequential, parallel) seconds, from recorded latencies."""
    totals = [_seconds(result) for result in results]
    return sum(s for s, _ in totals), sum(p for _, p in totals)


def percentile(values: list[float], percent: int) -> float | None:
    if len(values) < 2:
        return values[0] if values else None
    return quantiles(values, n=100, method="inclusive")[percent - 1]


def cost(calls) -> Decimal | None:
    """USD at list price, or None if there is nothing priced to add up."""
    if not calls or any(call.model not in PRICES for call in calls):
        return None
    return sum(
        (PRICES[c.model][0] * c.input_tokens + PRICES[c.model][1] * c.output_tokens) / 10**6
        for c in calls
    )


def _usage(calls) -> dict:
    latencies = [call.latency_s for call in calls]
    total = cost(calls)
    return {
        "calls": len(calls),
        "p50_call_s": percentile(latencies, 50),
        "p95_call_s": percentile(latencies, 95),
        "wait_s": sum(call.wait_s for call in calls),
        "input_tokens": sum(call.input_tokens for call in calls),
        "output_tokens": sum(call.output_tokens for call in calls),
        "cost_usd": None if total is None else float(total),
    }


def grounding(claims) -> dict:
    """Share of claims with a value whose quote checks out, at once and after the retry."""
    valued = [claim for claim in claims if claim.value is not None]
    passed = [claim for claim in valued if not claim.invalid]
    return {
        "claims": len(valued),
        "first_attempt": _ratio(sum(c.attempts == 1 for c in passed), len(valued)),
        "after_retry": _ratio(len(passed), len(valued)),
    }


def hitl_precision(results, gold: dict) -> dict:
    """Share of items sent to a human that carry a real perturbation."""
    routed = [(r.case_id, i.key) for r in results for i in r.items if i.requires_hitl]
    real = sum(
        gold[case]["items"].get(key, {}).get("expected_divergence")
        not in (None, DivergenceType.CONFIRMED_MATCH)
        for case, key in routed
    )
    return {"routed": len(routed), "precision": _ratio(real, len(routed))}


def _detection(raised: dict[str, set], gold: dict, case_ids: list[str]) -> dict:
    """Per case: was a dirty case's perturbation type raised, and did a clean case raise any?"""
    counts = {"dirty": 0, "detected": 0, "clean": 0, "false_alarms": 0}
    for case_id in case_ids:
        found = raised.get(case_id, set()) - {None, DivergenceType.CONFIRMED_MATCH}
        planted = {i["expected_divergence"] for i in gold[case_id]["items"].values()} - {
            DivergenceType.CONFIRMED_MATCH
        }
        if gold[case_id]["split"] == "dirty":
            counts["dirty"] += 1
            counts["detected"] += bool(planted & found)
        else:
            counts["clean"] += 1
            counts["false_alarms"] += bool(found)
    return counts


def _accuracy(answers: dict, gold: dict, case_ids: list[str]) -> dict:
    correct = sum(answer_matches(answers.get(c), gold[c]["answer"]) for c in case_ids)
    return {"correct": correct, "total": len(case_ids)}


def _models(results, baselines: dict, gold: dict) -> dict:
    """Which model handled which cases, and how many it got right (workers: no count)."""
    used = {"planner": {}, "worker": {}, "baseline": {}}
    for result in results:
        for call in result.telemetry:
            if call.role in ("planner", "worker"):
                used[call.role].setdefault(call.model, set()).add(result.case_id)
    for case, (_, call) in baselines.items():
        used["baseline"].setdefault(call.model, set()).add(case)
    right = {
        "planner": {r.case_id: answer_matches(r.answer, gold[r.case_id]["answer"]) for r in results},
        "baseline": {
            case: answer_matches(output.answer, gold[case]["answer"])
            for case, (output, _) in baselines.items()
        },
    }
    return {
        role: {
            model: {"cases": sorted(cases)}
            | ({"correct": sum(right[role][c] for c in cases)} if role in right else {})
            for model, cases in by_model.items()
        }
        for role, by_model in used.items()
    }


def score(results, gold: dict, failures: dict | None = None, baselines: dict | None = None) -> dict:
    """`failures` are cases that raised: they count as wrong but are not attributed to a stage."""
    failures = failures or {}
    baselines = baselines or {}
    case_ids = sorted({r.case_id for r in results} | set(failures))
    by_case = {result.case_id: result for result in results}
    expected = {
        (case, key): item["expected_divergence"]
        for case in case_ids
        for key, item in gold[case]["items"].items()
    }
    predicted = {(r.case_id, i.key): i.divergence for r in results for i in r.items}
    items = {(r.case_id, i.key): i for r in results for i in r.items}
    extracted = sum(
        _claim_matches(claim, gold[case]["items"][key][side])
        for case, key in expected
        if (case, key) in items
        for side, claim in zip("AB", items[case, key].claims, strict=True)
    )
    stages = {result.case_id: attribute(result, gold[result.case_id]) for result in results}
    calls = [call for result in results for call in result.telemetry]
    case_seconds = [_seconds(result)[1] for result in results]
    sequential, parallel = speedup(results)
    answers = {result.case_id: result.answer for result in results}
    dirty = {key: value for key, value in expected.items() if gold[key[0]]["split"] == "dirty"}
    baseline_answers = {case: output.answer for case, (output, _) in baselines.items()}
    raised = {case: set(output.divergences) for case, (output, _) in baselines.items()}
    pipeline_raised = {r.case_id: {i.divergence for i in r.items} for r in results}
    days = sorted(
        c.recorded_on.isoformat()
        for c in [*calls, *(t for _, t in baselines.values())]
        if c.recorded_on
    )
    return {
        "cases": len(case_ids),
        "recorded": {"first": days[0], "last": days[-1]} if days else None,
        "failed": failures,
        "accuracy": _accuracy(answers, gold, case_ids),
        "extraction": {"correct": extracted, "total": 2 * len(expected)},
        "divergence": {"pooled": prf(expected, predicted), "dirty": prf(dirty, predicted)},
        "attribution": {s: sum(found == s for found in stages.values()) for s in STAGES},
        "models": _models(results, baselines, gold),
        "grounding": grounding([c for r in results for i in r.items for c in i.claims]),
        "hitl": hitl_precision(results, gold),
        "detection": _detection(pipeline_raised, gold, case_ids),
        "performance": _usage(calls)
        | {
            "p50_case_s": percentile(case_seconds, 50),
            "p95_case_s": percentile(case_seconds, 95),
            "sequential_s": sequential,
            "parallel_s": parallel,
            "speedup": sequential / parallel if parallel else None,
        },
        "baseline": {
            "accuracy": _accuracy(baseline_answers, gold, case_ids),
            "detection": _detection(raised, gold, case_ids),
            "answered": len(baselines),
        }
        | _usage([telemetry for _, telemetry in baselines.values()]),
        "per_case": [
            {
                "case_id": case,
                "split": gold[case]["split"],
                "truth": gold[case]["answer"],
                "answer": None if answers.get(case) is None else f"{answers[case]:.4f}",
                "correct": answer_matches(answers.get(case), gold[case]["answer"]),
                "attribution": stages.get(case),
                "error": failures.get(case) or getattr(by_case.get(case), "error", None),
            }
            for case in case_ids
        ],
    }


def _number(value, spec: str = ".2f") -> str:
    return "n/a" if value is None else format(value, spec)


def _fraction(counts: dict) -> str:
    share = _ratio(counts["correct"], counts["total"])
    return f"{counts['correct']}/{counts['total']} ({_number(share, '.1%')})"


def _table(header: list[str], rows: list[list]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)


def _prf_table(scores: dict) -> str:
    return _table(
        ["Type", "Precision", "Recall", "F1", "Support"],
        [
            [kind, *(_number(s[m]) for m in ("precision", "recall", "f1")), s["support"]]
            for kind, s in scores.items()
        ],
    )


def _retriever_row(key: str, scores: dict | None) -> list:
    if scores is None:
        return [RETRIEVERS[key], "not recorded", "-", "-"]
    return [RETRIEVERS[key], *(f"{scores[m]:.3f}" for m in ("mrr_at_5", "ndcg_at_5", "recall_at_5"))]


def _spans(numbers: list[int]) -> str:
    """1, 2, 3, 7 -> '1-3, 7'."""
    spans = []
    for number in sorted(numbers):
        if spans and number == spans[-1][1] + 1:
            spans[-1][1] = number
        else:
            spans.append([number, number])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans)


def _models_section(report: dict) -> list[str]:
    place = {c["case_id"]: n for n, c in enumerate(report["per_case"], 1)}
    rows = []
    for role, by_model in report["models"].items():
        for model, found in by_model.items():
            right = f"{found['correct']}/{len(found['cases'])}" if "correct" in found else "-"
            numbers = _spans([place[case] for case in found["cases"]])
            rows.append([role.capitalize(), f"`{model}`", numbers, len(found["cases"]), right])
    section = [
        "## Models used",
        ("Case numbers count the cases in id order. Correct is the share of those cases answered "
        "correctly."),
        _table(["Role", "Model", "Case numbers", "Cases", "Correct"], rows),
    ]
    if recorded := report.get("recorded"):
        first, last = recorded["first"], recorded["last"]
        section.insert(2, f"Recorded {first}." if first == last else f"Recorded {first} to {last}.")
    if any(len(by_model) > 1 for role, by_model in report["models"].items() if role != "worker"):
        section.append(
            "The planner and baseline model changed part-way through the run. The "
            "pipeline-versus-baseline comparison below therefore mixes models; read the "
            "per-model rows above before treating it as one comparison."
        )
    return section


def render_markdown(report: dict) -> str:
    perf, base = report["performance"], report["baseline"]
    pipeline, single = report["detection"], base["detection"]
    ground, hitl = report["grounding"], report["hitl"]
    sections = [
        "# Benchmark report",
        (f"{report['cases']} FinanceBench `metrics-generated` cases, "
        f"{len(report['failed'])} failed to run."),
        "## Read this first",
        ("- The second source is a **synthetic** ledger built from the gold line items, with "
        "perturbations planted by code. These are not real-world disagreements.\n"
        "- Gold line items and formulas are **model-assisted** (drafted by Claude) and "
        "human-reviewed.\n"
        "- Each perturbed divergence class has only 8-9 cases, so one miss moves recall by more "
        "than 10 points.\n"
        "- Answers match within 0.5% or within their printed rounding. That is loose for small "
        "ratios: a `0.01` answer accepts `0.005`-`0.015`.\n"
        "- Two cases cannot be scored as correct under this rule, because FinanceBench prints a "
        "rounded answer with a trailing zero: `financebench_id_04980` (`$4.60` vs 4.6250) and "
        "`financebench_id_05718` (`$0.40` vs 0.3890). The ceiling for a perfect run on all 50 "
        "is 96%."),
        *_models_section(report),
        "## Pipeline and single-prompt baseline",
        _table(
            ["", "Pipeline", "Baseline"],
            [
                ["Answer accuracy", _fraction(report["accuracy"]), _fraction(base["accuracy"])],
                [
                    "Dirty cases detected",
                    f"{pipeline['detected']}/{pipeline['dirty']}",
                    f"{single['detected']}/{single['dirty']}",
                ],
                [
                    "False alarms on clean cases",
                    f"{pipeline['false_alarms']}/{pipeline['clean']}",
                    f"{single['false_alarms']}/{single['clean']}",
                ],
                ["p50 call latency (s)", _number(perf["p50_call_s"]), _number(base["p50_call_s"])],
                ["Input tokens", perf["input_tokens"], base["input_tokens"]],
                ["Output tokens", perf["output_tokens"], base["output_tokens"]],
                [
                    "Cost at list price (USD)",
                    _number(perf["cost_usd"], ".4f"),
                    _number(base["cost_usd"], ".4f"),
                ],
            ],
        ),
        "## Divergence classification, all cases",
        _prf_table(report["divergence"]["pooled"]),
        "## Divergence classification, dirty split",
        _prf_table(report["divergence"]["dirty"]),
        "## Extraction, grounding and review routing",
        (f"- Extraction accuracy: {_fraction(report['extraction'])} claims\n"
        f"- Citation grounding rate: {_number(ground['first_attempt'], '.1%')} first attempt, "
        f"{_number(ground['after_retry'], '.1%')} after retry ({ground['claims']} claims)\n"
        f"- HITL routing precision: {_number(hitl['precision'], '.1%')} ({hitl['routed']} routed)"),
        "## Error attribution",
        _table(["Stage", "Cases"], [[k, v] for k, v in report["attribution"].items()]),
        "## Latency",
        ("Sequential and parallel times are computed from recorded latencies (sum of all calls "
        "against the critical path); request pacing would hide them in wall-clock time."),
        (f"- Per case: p50 {_number(perf['p50_case_s'])} s, p95 {_number(perf['p95_case_s'])} s\n"
        f"- Per call: p50 {_number(perf['p50_call_s'])} s, p95 {_number(perf['p95_call_s'])} s\n"
        f"- Sequential {_number(perf['sequential_s'], '.1f')} s, parallel "
        f"{_number(perf['parallel_s'], '.1f')} s, speedup {_number(perf['speedup'])}x\n"
        f"- Rate-limit wait, not counted above: {_number(perf['wait_s'], '.1f')} s"),
    ]
    if retrieval := report.get("retrieval"):
        sections += [
            "## Retrieval",
            (f"Ranking every page of each filing against its question, {retrieval['cases']} cases. "
            "Retrieval is measured on its own: the pipeline is handed the gold pages. "
            f"Embeddings are local ({retrieval['embedding_model']})."),
            _table(
                ["Method", "MRR@5", "NDCG@5", "Recall@5"],
                [_retriever_row(key, scores) for key, scores in retrieval["methods"].items()],
            ),
            ("The table-of-contents method is inspired by STAIR (Kumar et al., arXiv:2609.03874) "
            "and is not a reimplementation: STAIR is a fine-tuned model that holds a document's "
            "structure in its parameters, while here a general LLM reads a table of contents "
            "that code extracted. It is also the only method that calls an LLM. "
            "Its heading rules were developed against these same filings, with no holdout. "
            "Each of these questions names a financial statement, which favors picking sections by title; "
            "do not expect the same score on open-ended questions."),
        ]
    wrong = [c for c in report["per_case"] if not c["correct"] or c["attribution"]]
    if wrong:
        sections += [
            "## Cases with an error",
            _table(
                ["Case", "Split", "Truth", "Answer", "Stage"],
                [
                    [c["case_id"], c["split"], c["truth"], c["answer"], c["attribution"] or "-"]
                    for c in wrong
                ],
            ),
        ]
    return "\n\n".join(sections) + "\n"
