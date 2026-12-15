"""Every LLM call goes through here: record/replay, pacing, rate-limit backoff."""

import asyncio
import hashlib
import json
import os
import random
import time
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ValidationError
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError, UnexpectedModelBehavior

from agentic_truth_reconciler.models import CallTelemetry

RETRY_STATUSES = {429, 503}
BASE_DELAY_S = 2.0
MAX_DELAY_S = 60.0

class ReplayMiss(Exception):
    """No usable recording for this call."""

def load_models() -> tuple[str, str]:
    """(planner, worker) model IDs for live calls."""
    return (
        os.getenv("PLANNER_MODEL") or "google:gemini-3.8-flash",
        os.getenv("WORKER_MODEL") or "google:gemini-3.5-flash-lite",
    )

async def agent_transport(model, system, prompt, output_type):
    result = await Agent(model, output_type=output_type, system_prompt=system).run(prompt)
    return result.output, result.usage.input_tokens, result.usage.output_tokens

class LLM:
    """`replay` reads recordings, `live` calls and records, `resume` calls only what is missing."""

    def __init__(
        self,
        mode: Literal["replay", "live", "resume"],
        record_dir: Path,
        transport=agent_transport,
        max_concurrent: int | None = None,
        min_interval: float | None = None,
        max_retries: int = 5,
        sleep=asyncio.sleep,
        clock=time.monotonic,
        jitter=random.random,
    ):
        if max_concurrent is None:
            max_concurrent = int(os.getenv("MAX_CONCURRENT_LLM_CALLS") or 3)
        if min_interval is None:
            min_interval = float(os.getenv("LLM_MIN_INTERVAL_SEC") or 4.5)
        self.mode = mode
        self.record_dir = record_dir
        self.transport = transport
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.sleep = sleep
        self.clock = clock
        self.jitter = jitter
        self._slots = asyncio.Semaphore(max_concurrent)
        self._pacing = asyncio.Lock()
        self._next_start = float("-inf")

    async def call[T: BaseModel](
        self, role: str, model: str, system: str, prompt: str, output_type: type[T]
    ) -> tuple[T, CallTelemetry]:
        # The model is left out of the key, so a run resumed on another model still replays.
        key = json.dumps([role, system, prompt, output_type.__name__])
        path = self.record_dir / f"{hashlib.sha256(key.encode('utf-8')).hexdigest()}.json"
        if self.mode != "live" and path.exists():
            recording = json.loads(path.read_text(encoding="utf-8"))
            if "error" not in recording:
                try:
                    output = output_type.model_validate(recording["output"])
                    return output, CallTelemetry.model_validate(recording["telemetry"])
                except ValidationError:
                    pass  # recorded under an older schema
            elif self.mode == "replay":
                raise UnexpectedModelBehavior(recording["error"])
        if self.mode == "replay":
            raise ReplayMiss(f"no recording for {role} call {path.name}; run with --live or --resume")

        try:
            output, telemetry = await self._request(role, model, system, prompt, output_type)
        except UnexpectedModelBehavior as error:
            # Recorded too, so a replay fails this case the way the live run did.
            self._record(path, {"error": error.message})
            raise
        recording = {"output": output.model_dump(mode="json"), "telemetry": telemetry.model_dump(mode="json")}
        self._record(path, recording)
        return output, telemetry

    def _record(self, path: Path, recording: dict) -> None:
        self.record_dir.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(recording, indent=2), encoding="utf-8")
        os.replace(tmp, path)

    async def _request(self, role, model, system, prompt, output_type):
        started = self.clock()
        attempt = 0
        while True:
            try:
                async with self._slots:
                    await self._pace()
                    sent = self.clock()
                    output, input_tokens, output_tokens = await self.transport(
                        model, system, prompt, output_type
                    )
                    done = self.clock()
                break
            except ModelHTTPError as error:
                if error.status_code not in RETRY_STATUSES or attempt == self.max_retries:
                    raise
                # retry_after covers both the Retry-After header and Gemini's RetryInfo body.
                delay = error.retry_after
                if delay is not None and delay > MAX_DELAY_S:
                    raise  # a daily quota, not a burst limit: waiting would stall the run for hours
                if delay is None:
                    delay = min(MAX_DELAY_S, BASE_DELAY_S * 2**attempt) + self.jitter()
                await self.sleep(delay)
                attempt += 1
        latency = done - sent
        return output, CallTelemetry(
            role=role,
            model=model,
            latency_s=latency,
            wait_s=done - started - latency,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            recorded_on=date.today(),
        )

    async def _pace(self):
        async with self._pacing:
            wait = self._next_start - self.clock()
            if wait > 0:
                await self.sleep(wait)
            self._next_start = self.clock() + self.min_interval
