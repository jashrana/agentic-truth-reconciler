"""The benchmark loop: which errors fail one case and which stop the run."""

import sqlite3
from contextlib import closing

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


def fake_run(monkeypatch, tmp_path, error=None):
    """Point run.main at a temporary repository holding an old database."""
    saved = []

    async def benchmark(cases, llm, models, store, scratch_root):
        saved.append(store.path)
        if error:
            raise error
        return [], {}, {}

    old = Store(tmp_path / "data" / "reconciler.db")
    old.log("old-run", "started", {})
    dataset = tmp_path / "evals" / "dataset"
    dataset.mkdir(parents=True)
    case = '{"case_id": "a", "company": "c", "doc_name": "d", "question": "q", "sources": []}'
    (dataset / "clean_split.json").write_text(f"[{case}]", encoding="utf-8")
    (dataset / "dirty_split.json").write_text("[]", encoding="utf-8")
    (dataset / "gold_labels.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(run, "ROOT", tmp_path)
    monkeypatch.setattr(run, "REPORTS", tmp_path / "evals" / "reports")
    monkeypatch.setattr(run, "run_benchmark", benchmark)
    return old.path, saved


def events(path):
    with closing(sqlite3.connect(path)) as db:
        return [run_id for (run_id,) in db.execute("SELECT run_id FROM audit")]


@pytest.mark.parametrize(
    ("argv", "kept"),
    [([], False), (["--no-reset-db"], True), (["--case", "a"], True),
     (["--case", "a", "--reset-db"], False)],
)
def test_full_runs_start_with_a_clean_database(monkeypatch, tmp_path, argv, kept):
    database, _ = fake_run(monkeypatch, tmp_path)
    run.main(argv)
    assert events(database) == (["old-run"] if kept else [])
    assert [p.name for p in database.parent.iterdir()] == ["reconciler.db"]


def test_a_stopped_run_keeps_the_old_database(monkeypatch, tmp_path):
    database, _ = fake_run(monkeypatch, tmp_path, run.StopRun("quota"))
    with pytest.raises(SystemExit):
        run.main([])
    assert events(database) == ["old-run"]



@pytest.mark.parametrize(
    ("argv", "expected"),
    [([], "replay"), (["--live"], "live"), (["--resume"], "resume"),
     (["--live", "--resume"], "resume")],
)
def test_live_with_resume_means_resume(monkeypatch, tmp_path, argv, expected):
    fake_run(monkeypatch, tmp_path)
    modes = []
    monkeypatch.setattr(run, "LLM", lambda mode, record_dir: modes.append(mode))
    run.main(argv)
    assert modes == [expected]
