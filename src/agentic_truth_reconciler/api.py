"""HTTP access to results and the human review queue. No authentication: run it locally.

uv run uvicorn agentic_truth_reconciler.api:app
"""

import json
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator
from pydantic_ai.exceptions import ModelHTTPError, UserError

from .llm import LLM, ReplayMiss, load_models
from .models import Case, HITLReviewItem, ReconciliationResult, Unit
from .orchestrator.pipeline import run_case
from .store import Store


class Resolution(BaseModel):
    value: Decimal = Field(max_digits=30)
    unit: Unit


class ReconcileRequest(BaseModel):
    """A benchmark case by id, or a whole case. `replay` reads recordings, `resume` calls the
    model only for what is not recorded, `live` calls the model and records."""

    case_id: str | None = None
    case: Case | None = None
    mode: Literal["replay", "resume", "live"] = "replay"

    @model_validator(mode="after")
    def _one_of_case_or_id(self) -> "ReconcileRequest":
        if (self.case_id is None) == (self.case is None):
            raise ValueError("give exactly one of case_id and case")
        if self.case:
            kinds = sorted(source.source_type for source in self.case.sources)
            if kinds != ["filing_excerpt", "synthetic_ledger"]:
                raise ValueError("a case needs one filing_excerpt and one synthetic_ledger source")
            if len({source.source_id for source in self.case.sources}) != 2:
                raise ValueError("the two sources need different source_id values")
        return self


def _benchmark_cases(dataset: Path) -> dict[str, Case]:
    cases = [
        Case.model_validate(case)
        for split in ("clean", "dirty")
        for case in json.loads((dataset / f"{split}_split.json").read_text(encoding="utf-8"))
    ]
    return {case.case_id: case for case in cases}


def create_app(
    store: Store | None = None,
    llm=None,
    cases: dict[str, Case] | None = None,
    scratch: Path = Path(".scratch"),
) -> FastAPI:
    """`llm` and `cases` default to the recorded benchmark under evals/, relative to the cwd."""
    store = store or Store(Path("data") / "reconciler.db")
    app = FastAPI(title="Agentic Truth Reconciler")
    clients: dict[str, LLM] = {}  # one per mode, so pacing and the concurrency cap are shared

    @app.get("/reviews")
    def reviews() -> list[HITLReviewItem]:
        return store.pending_reviews()

    @app.get("/results/{run_id}")
    def result(run_id: str) -> ReconciliationResult:
        try:
            return store.load_result(run_id)
        except KeyError as exc:
            raise HTTPException(404, exc.args[0]) from exc

    @app.post("/reconcile")
    async def reconcile(request: ReconcileRequest) -> ReconciliationResult:
        nonlocal cases
        if request.mode != "replay" and os.getenv("RECONCILER_ALLOW_LIVE") != "1":
            raise HTTPException(403, "set RECONCILER_ALLOW_LIVE=1 to let HTTP clients spend model calls")
        case = request.case
        if case is None:
            cases = cases or _benchmark_cases(Path("evals") / "dataset")
            if request.case_id not in cases:
                raise HTTPException(404, f"no case {request.case_id}")
            case = cases[request.case_id]
        run_id = f"{datetime.now():%Y%m%dT%H%M%S%f}_{case.case_id}"
        if llm is None and request.mode not in clients:
            clients[request.mode] = LLM(request.mode, Path("evals") / "recorded_responses")
        model_llm = llm or clients[request.mode]
        try:
            result = await run_case(case, model_llm, load_models(), run_id, scratch)
        except ReplayMiss as exc:
            raise HTTPException(409, f"{exc}; use mode resume or live to call the model") from exc
        except UserError as exc:
            raise HTTPException(503, "no model credentials are configured") from exc
        except ModelHTTPError as exc:
            raise HTTPException(502, f"the model API returned HTTP {exc.status_code}") from exc
        store.save_result(result)
        return result

    @app.post("/reviews/{review_id}/resolve")
    def resolve(review_id: int, resolution: Resolution) -> ReconciliationResult:
        try:
            return store.resolve(review_id, resolution.value, resolution.unit)
        except KeyError as exc:
            raise HTTPException(404, exc.args[0]) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    return app


app = create_app()
