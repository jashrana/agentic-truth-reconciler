"""Build the one JSON payload an interactive dashboard reads, from recorded data only.

Every case is replayed offline (no key, no network) with the same code as `evals.page.replay_trace`.
A field the recorded data lacks is left out, never filled in.

uv run python -m evals.dashboard_data
"""

import asyncio
import json
import tempfile
from pathlib import Path

from agentic_truth_reconciler.llm import LLM, load_models
from agentic_truth_reconciler.models import Case
from agentic_truth_reconciler.orchestrator import planner
from agentic_truth_reconciler.orchestrator.pipeline import run_case

from . import page
from .baseline import run_baseline
from .metrics import answer_matches
from .run import _read, _write

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "evals" / "reports"
OUT = REPORTS / "dashboard.json"


def _cases() -> list[Case]:
    dataset = ROOT / "evals" / "dataset"
    both = [Case.model_validate(c) for split in ("clean", "dirty") for c in _read(dataset / f"{split}_split.json")]
    return sorted(both, key=lambda case: case.case_id)


def _text(value) -> str | None:
    return None if value is None else format(value.normalize(), "f")


def _claim(side: str, claim) -> dict:
    return {
        "source": side,
        "source_id": claim.source_id,
        "value": _text(claim.value),
        "unit": None if claim.unit is None else str(claim.unit),
        "source_label": claim.source_label,
        "fiscal_period": claim.fiscal_period,
        "page_or_section": claim.page_or_section,
        "evidence_quote": claim.evidence_quote,
        "invalid": claim.invalid,
        "attempts": claim.attempts,
    }


def _item(item) -> dict:
    return {
        "key": item.key,
        "verdict": None if item.divergence is None else str(item.divergence),
        "value": _text(item.value),
        "requires_hitl": item.requires_hitl,
        "claims": [_claim(side, claim) for side, claim in zip("AB", item.claims, strict=True)],
    }


async def _replay(cases: list[Case]) -> dict[str, tuple]:
    """(case, pipeline result, plan, baseline output) for each case, from the recordings."""
    llm, models = LLM("replay", ROOT / "evals" / "recorded_responses"), load_models()
    found = {}
    with tempfile.TemporaryDirectory() as scratch:
        for case in cases:
            result = await run_case(case, llm, models, f"dashboard_{case.case_id}", Path(scratch))
            plan, _ = await planner.plan(llm, models[0], case.question)
            baseline, _ = await run_baseline(case, llm, models[0])
            found[case.case_id] = (case, result, plan, baseline)
    return found


def _summary(report: dict) -> dict:
    accuracy, base = report["accuracy"], report["baseline"]
    found, single = report["detection"], base["detection"]
    ground, extraction = report["grounding"], report["extraction"]
    summary_accuracy = {
        "all": {
            "cases": accuracy["total"],
            "pipeline_correct": accuracy["correct"],
            "baseline_correct": base["accuracy"]["correct"],
        },
        "ceiling": {"correct": report["cases"] - page.UNSCORABLE, "cases": report["cases"]},
    }
    if split := page._model_split(report):
        cases, ours, theirs = split[-1]
        summary_accuracy["same_model"] = {"cases": cases, "pipeline_correct": ours, "baseline_correct": theirs}
    return {
        "accuracy": summary_accuracy,
        "detection": {
            "planted": found["dirty"],
            "caught": found["detected"],
            "baseline_caught": single["detected"],
            "clean": found["clean"],
            "false_alarms": found["false_alarms"],
            "baseline_false_alarms": single["false_alarms"],
        },
        "cost_usd": {"pipeline": report["performance"]["cost_usd"], "baseline": base["cost_usd"]},
        "grounding": {
            "claims": ground["claims"],
            "first_attempt": ground["first_attempt"],
            "after_retry": ground["after_retry"],
            "values_correct": extraction["correct"],
            "values_total": extraction["total"],
        },
    }


def _case(recorded: dict, replayed: tuple, model_of: dict) -> dict:
    case, result, plan, baseline = replayed
    case_id = recorded["case_id"]
    row = {
        "case_id": case_id,
        "question": case.question,
        "truth": recorded["truth"],
        "answer": recorded["answer"],
        "correct": recorded["correct"],
        "error_type": "planted" if recorded["split"] == "dirty" else "clean",
        "models": {role: model_of[role][case_id] for role in ("planner", "baseline")},
        "baseline": {
            "answer": None if baseline.answer is None else f"{baseline.answer:.4f}",
            "correct": answer_matches(baseline.answer, recorded["truth"]),
        },
        "plan": {
            "items": [
                {"key": s.key, "concept": str(s.concept), "fiscal_period": s.fiscal_period, "description": s.description}
                for s in plan.items
            ],
            "formula": plan.formula,
            "answer_unit": str(plan.answer_unit),
        },
        "items": [_item(item) for item in result.items],
        "provisional": result.is_provisional,
    }
    if recorded["error"]:
        row["error"] = recorded["error"]
    return row


def _retrieval(retrieval: dict) -> dict:
    """Only the top five pages were recorded, so a gold page ranked lower has no rank (null)."""
    rows = [
        {
            "case_id": case["case_id"],
            "gold_pages": case["gold_pages"],
            "gold_rank": {
                method: next((n for n, p in enumerate(found["top_5"], 1) if p in case["gold_pages"]), None)
                for method, found in case["methods"].items()
            },
        }
        for case in retrieval["per_case"]
    ]
    return {"methods": retrieval["methods"], "per_case": rows}


def build_payload(report: dict, retrieval: dict) -> dict:
    replayed = asyncio.run(_replay(_cases()))
    model_of = {
        role: {case: model for model, found in report["models"][role].items() for case in found["cases"]}
        for role in ("planner", "baseline")
    }
    return {
        "summary": _summary(report),
        "caveats": page.caveats(report, retrieval),
        "cases": [_case(row, replayed[row["case_id"]], model_of) for row in report["per_case"]],
        "retrieval": _retrieval(retrieval),
        "models": [
            {"role": role, "model": model, "cases": found["cases"]}
            | ({"correct": found["correct"]} if "correct" in found else {})
            for role, by_model in report["models"].items()
            for model, found in by_model.items()
        ],
    }


def to_json(payload: dict) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    report, retrieval = _read(REPORTS / "report.json"), _read(REPORTS / "retrieval.json")
    text = to_json(build_payload(report, retrieval))
    _write(OUT, text)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text) // 1024} KiB)")


if __name__ == "__main__":
    main()
