"""HTTP access to results and the human review queue. No authentication: run it locally.

uv run uvicorn agentic_truth_reconciler.api:create_app --factory
"""

from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .models import HITLReviewItem, ReconciliationResult, Unit
from .store import Store


class Resolution(BaseModel):
    value: Decimal = Field(max_digits=30)
    unit: Unit


def create_app(store: Store | None = None) -> FastAPI:
    store = store or Store(Path("data") / "reconciler.db")
    app = FastAPI(title="Agentic Truth Reconciler")

    @app.get("/reviews")
    def reviews() -> list[HITLReviewItem]:
        return store.pending_reviews()

    @app.get("/results/{run_id}")
    def result(run_id: str) -> ReconciliationResult:
        try:
            return store.load_result(run_id)
        except KeyError as exc:
            raise HTTPException(404, exc.args[0]) from exc

    @app.post("/reviews/{review_id}/resolve")
    def resolve(review_id: int, resolution: Resolution) -> ReconciliationResult:
        try:
            return store.resolve(review_id, resolution.value, resolution.unit)
        except KeyError as exc:
            raise HTTPException(404, exc.args[0]) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    return app
