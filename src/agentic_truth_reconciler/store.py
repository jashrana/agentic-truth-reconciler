"""SQLite store for results, the human review queue and the audit trail."""

import json
import sqlite3
from contextlib import closing, contextmanager
from decimal import Decimal
from pathlib import Path

from .models import HITLReviewItem, ReconciliationResult, Unit, to_base
from .orchestrator.pipeline import compute

_DOLLARS = {Unit.USD, Unit.USD_THOUSANDS, Unit.USD_MILLIONS, Unit.USD_BILLIONS}


def _kind(unit: Unit) -> str:
    """Dollar scales convert into each other; other units stand alone."""
    return "USD" if unit in _DOLLARS else unit


_SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    run_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES results (run_id),
    case_id TEXT NOT NULL,
    key TEXT NOT NULL,
    provisional_value TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'resolved')),
    resolved_value TEXT,
    UNIQUE (run_id, key)
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    run_id TEXT NOT NULL,
    event TEXT NOT NULL,
    payload TEXT NOT NULL
);
"""


class Store:
    """Values are held in base units (dollars, ratios), as `ItemResult.value` is."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(_SCHEMA)

    @contextmanager
    def _db(self):
        """One connection and one transaction per operation, so any thread may call."""
        with closing(sqlite3.connect(self.path)) as db, db:
            yield db

    def save_result(self, result: ReconciliationResult) -> None:
        """Insert a new run and queue a review for each item that needs one."""
        with self._db() as db:
            db.execute(
                "INSERT INTO results VALUES (?, ?, ?)",
                (result.run_id, result.case_id, result.model_dump_json()),
            )
            for item in result.items:
                if item.requires_hitl:
                    value = None if item.value is None else str(item.value)
                    db.execute(
                        "INSERT INTO reviews (run_id, case_id, key, provisional_value)"
                        " VALUES (?, ?, ?, ?)",
                        (result.run_id, result.case_id, item.key, value),
                    )
            self._audit(
                db,
                result.run_id,
                "result_saved",
                {"answer": str(result.answer), "provisional": result.is_provisional},
            )

    def load_result(self, run_id: str) -> ReconciliationResult:
        with self._db() as db:
            return self._load(db, run_id)

    def has_held_review(self) -> bool:
        """True once any review was queued, resolved or not."""
        with self._db() as db:
            return db.execute("SELECT EXISTS (SELECT 1 FROM reviews)").fetchone()[0] == 1

    def pending_reviews(self) -> list[HITLReviewItem]:
        with self._db() as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM reviews WHERE status = 'pending' ORDER BY id")
            return [HITLReviewItem.model_validate(dict(row)) for row in rows]

    def resolve(self, review_id: int, value: Decimal, unit: Unit) -> ReconciliationResult:
        """Apply a human's value and recompute the answer. A review resolves only once."""
        base = to_base(value, unit)
        with self._db() as db:
            # Writing first takes the database lock, so concurrent resolves cannot lose updates.
            claimed = db.execute(
                "UPDATE reviews SET status = 'resolved', resolved_value = ?"
                " WHERE id = ? AND status = 'pending'",
                (str(base), review_id),
            ).rowcount
            row = db.execute(
                "SELECT run_id, key FROM reviews WHERE id = ?", (review_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"no review {review_id}")
            if not claimed:
                raise ValueError(f"review {review_id} is already resolved")
            run_id, key = row
            result = self._load(db, run_id)
            item = next(i for i in result.items if i.key == key)
            kinds = {_kind(c.unit) for c in item.claims if c.unit is not None}
            if kinds and _kind(unit) not in kinds:
                # Raising rolls back the claim above, so the review stays open.
                raise ValueError(f"unit {unit} does not match this item's unit")
            items = [
                item.model_copy(update={"value": base, "requires_hitl": False})
                if item.key == key
                else item
                for item in result.items
            ]
            result = compute(result.model_copy(update={"items": items}))
            db.execute(
                "UPDATE results SET payload = ? WHERE run_id = ?",
                (result.model_dump_json(), run_id),
            )
            self._audit(
                db,
                run_id,
                "review_resolved",
                {"review_id": review_id, "key": key, "value": str(value), "unit": unit},
            )
        return result

    def log(self, run_id: str, event: str, payload: dict) -> None:
        with self._db() as db:
            self._audit(db, run_id, event, payload)

    @staticmethod
    def _load(db, run_id: str) -> ReconciliationResult:
        row = db.execute("SELECT payload FROM results WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(f"no run {run_id}")
        return ReconciliationResult.model_validate_json(row[0])

    @staticmethod
    def _audit(db, run_id: str, event: str, payload: dict) -> None:
        db.execute(
            "INSERT INTO audit (run_id, event, payload) VALUES (?, ?, ?)",
            (run_id, event, json.dumps(payload)),
        )
