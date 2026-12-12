"""The benchmark loop: which errors fail one case and which stop the run."""

import pytest
from pydantic_ai.exceptions import ModelHTTPError, UserError

from agentic_truth_reconciler.llm import ReplayMiss
from agentic_truth_reconciler.models import Case, Source
from agentic_truth_reconciler.store import Store
from evals import run


def cases():
    sources = [
        Source(source_id=kind, source_type=kind, content=kind)
        for kind in ("filing_excerpt", "synthetic_ledger")
    ]
    return [
        Case(case_id=i, company="Acme", doc_name="D", question=i, sources=sources)
        for i in ("a", "b")
    ]


class FailingLLM:
    def __init__(self, error):
        self.error = error
        self.calls = []

    async def call(self, role, model, system, prompt, output_type):
        self.calls.append(role)
        raise self.error


async def bench(tmp_path, llm):
    store = Store(tmp_path / "db.sqlite3")
    return await run.run_benchmark(cases(), llm, ("p", "w"), store, tmp_path)


@pytest.mark.parametrize("error", [RuntimeError("bug"), ModelHTTPError(503, "m")])
async def test_one_failed_case_does_not_stop_the_run(tmp_path, error):
    llm = FailingLLM(error)
    results, baselines, failures = await bench(tmp_path, llm)
    assert (results, baselines, list(failures)) == ([], {}, ["a", "b"])
    assert llm.calls == ["planner", "baseline"] * 2


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (ModelHTTPError(429, "m"), "--resume"),
        (ModelHTTPError(400, "m"), "400"),
        (ReplayMiss("no recording; run with --live"), "--live"),
        (UserError("set GEMINI_API_KEY"), "GEMINI_API_KEY"),
    ],
)
async def test_hopeless_errors_stop_the_run(tmp_path, error, message):
    llm = FailingLLM(error)
    with pytest.raises(run.StopRun, match=message):
        await bench(tmp_path, llm)
    assert llm.calls == ["planner"]
