"""Run the benchmark and write evals/reports/report.{json,md}.

uv run python -m evals.run [--live | --resume] [--case ID]
"""

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from pydantic_ai.exceptions import ModelHTTPError, UserError

from agentic_truth_reconciler.llm import LLM, ReplayMiss, load_models
from agentic_truth_reconciler.models import Case
from agentic_truth_reconciler.orchestrator.pipeline import run_case
from agentic_truth_reconciler.store import Store

from .baseline import run_baseline
from .metrics import render_markdown, score

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "evals" / "reports"


class StopRun(Exception):
    """An error every remaining case would hit too."""


def _stop_if_hopeless(exc: Exception) -> None:
    if isinstance(exc, (ReplayMiss, UserError)):
        raise StopRun(str(exc)) from exc
    if isinstance(exc, ModelHTTPError) and 400 <= exc.status_code < 500:
        hint = (
            "quota exhausted; recordings are kept, rerun with --resume"
            if exc.status_code == 429
            else str(exc)
        )
        raise StopRun(f"HTTP {exc.status_code}: {hint}") from exc


async def run_benchmark(
    cases: list[Case], llm, models: tuple[str, str], store: Store, scratch_root: Path
):
    """One case at a time. Returns (results, baselines by case, failures by case)."""
    results, baselines, failures = [], {}, {}
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    for case in cases:
        print(f"running {case.case_id}", flush=True)
        try:
            run_id = f"{stamp}_{case.case_id}"
            result = await run_case(case, llm, models, run_id, scratch_root)
            store.save_result(result)
            results.append(result)
        except Exception as exc:  # noqa: BLE001 - one broken case must not lose the others
            _stop_if_hopeless(exc)
            failures[case.case_id] = repr(exc)
        try:
            baselines[case.case_id] = await run_baseline(case, llm, models[0])
        except Exception as exc:  # noqa: BLE001
            _stop_if_hopeless(exc)
            print(f"baseline failed for {case.case_id}: {exc!r}", file=sys.stderr)
    return results, baselines, failures


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the reconciliation benchmark.")
    parser.add_argument("--live", action="store_true", help="call the model and record")
    parser.add_argument("--resume", action="store_true", help="call only what is not recorded")
    parser.add_argument("--case", help="run one case and print its report without writing files")
    parser.add_argument(
        "--reset-db",
        action=argparse.BooleanOptionalAction,
        help="replace data/benchmark.db (default: yes for a full run, no with --case)",
    )
    args = parser.parse_args(argv)

    load_dotenv(ROOT / ".env")
    dataset = ROOT / "evals" / "dataset"
    cases = [
        Case.model_validate(case)
        for split in ("clean", "dirty")
        for case in _read(dataset / f"{split}_split.json")
    ]
    cases = sorted(cases, key=lambda case: case.case_id)
    if args.case:
        cases = [case for case in cases if case.case_id == args.case]
        if not cases:
            parser.error(f"no case {args.case}")

    mode = "resume" if args.resume else "live" if args.live else "replay"
    llm = LLM(mode, ROOT / "evals" / "recorded_responses")
    # A reset builds a new database beside the old one, which is replaced only if the run
    # finishes, so a stopped run does not cost the existing reviews and audit trail.
    reset = args.case is None if args.reset_db is None else args.reset_db
    database = ROOT / "data" / "benchmark.db"  # the review queue lives in reconciler.db
    target = database.with_name(database.name + ".new") if reset else database
    if reset:
        target.unlink(missing_ok=True)
    store = Store(target)
    try:
        results, baselines, failures = asyncio.run(
            run_benchmark(cases, llm, load_models(), store, ROOT / ".scratch")
        )
    except StopRun as exc:
        if reset:
            target.unlink(missing_ok=True)
        sys.exit(f"stopped: {exc}")
    if reset:
        os.replace(target, database)

    report = score(results, _read(dataset / "gold_labels.json"), failures, baselines)
    if (retrieval := REPORTS / "retrieval.json").exists():
        report["retrieval"] = _read(retrieval)
    if args.case:
        print(render_markdown(report))
        return
    _write(REPORTS / "report.json", json.dumps(report, indent=2))
    _write(REPORTS / "report.md", render_markdown(report))
    print(f"wrote {REPORTS / 'report.md'}")


if __name__ == "__main__":
    main()
