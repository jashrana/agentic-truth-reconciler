"""Run one isolated worker per source, concurrently."""

import asyncio
import os
from pathlib import Path

from ..agents import worker
from ..models import LineItemSpec, Source

_MAX_WORKERS = 5


async def dispatch(
    llm,
    model: str,
    run_id: str,
    sources: list[Source],
    items: list[LineItemSpec],
    scratch_root: Path = Path(".scratch"),
):
    """Extract every source and write `<scratch_root>/<run_id>/worker_<source_id>.json` for each."""
    run_dir = scratch_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    slots = asyncio.Semaphore(_MAX_WORKERS)

    async def run(source: Source):
        async with slots:
            claim_set, calls = await worker.extract(llm, model, run_id, source, items)
        path = run_dir / f"worker_{source.source_id}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(claim_set.model_dump_json(indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return claim_set, calls

    # Let every worker finish before failing, so completed calls are recorded for --resume.
    results = await asyncio.gather(*map(run, sources), return_exceptions=True)
    for result in results:
        if isinstance(result, BaseException):
            raise result
    return [claim_set for claim_set, _ in results], [t for _, calls in results for t in calls]
