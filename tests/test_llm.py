"""Offline tests for the LLM wrapper: scripted transport, fake clock."""

import asyncio
from datetime import date
from itertools import pairwise

import pytest
from pydantic import BaseModel
from pydantic_ai.exceptions import ModelHTTPError, UnexpectedModelBehavior
from pydantic_ai.models.test import TestModel

from agentic_truth_reconciler.llm import LLM, ReplayMiss, agent_transport, load_models


class Out(BaseModel):
    x: int

class FakeTime:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def clock(self):
        return self.now

    async def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds
        await asyncio.sleep(0)

@pytest.fixture
def fake_time():
    return FakeTime()

@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("MAX_CONCURRENT_LLM_CALLS", "LLM_MIN_INTERVAL_SEC", "PLANNER_MODEL", "WORKER_MODEL"):
        monkeypatch.delenv(name, raising=False)

def scripted(replies):
    """Transport that plays back replies in order; exceptions are raised."""
    replies = list(replies)
    calls = []

    async def transport(model, system, prompt, output_type):
        calls.append(prompt)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    transport.calls = calls
    return transport

def make(mode, path, fake_time, transport, **kwargs):
    kwargs.setdefault("min_interval", 0)
    return LLM(mode, path, transport=transport, sleep=fake_time.sleep,
               clock=fake_time.clock, jitter=lambda: 0, **kwargs)

def call(llm, prompt="p", model="m"):
    return llm.call("worker", model, "s", prompt, Out)

def ok(x=1):
    return (Out(x=x), 10, 5)

def http(status, **kwargs):
    return ModelHTTPError(status, "m", **kwargs)

async def test_429_honors_retry_after(tmp_path, fake_time):
    transport = scripted([http(429, headers={"retry-after": "7"}), ok()])
    out, tel = await call(make("live", tmp_path, fake_time, transport))
    assert out.x == 1
    assert 7 in fake_time.sleeps
    assert tel.wait_s >= 7
    assert tel.latency_s < 7

async def test_429_honors_gemini_retry_delay_in_body(tmp_path, fake_time):
    body = {"error": {"details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "23s"}]}}
    error = http(429, body=body)
    error.retry_after = 23.0  # what pydantic-ai's Google model sets from the body
    await call(make("live", tmp_path, fake_time, scripted([error, ok()])))
    assert fake_time.sleeps == [23.0]

async def test_daily_quota_raises_instead_of_sleeping_for_hours(tmp_path, fake_time):
    error = http(429)
    error.retry_after = 6420.0  # "Please retry in 1h47m" on a free-tier daily limit
    transport = scripted([error, ok()])
    with pytest.raises(ModelHTTPError):
        await call(make("live", tmp_path, fake_time, transport))
    assert fake_time.sleeps == []
    assert len(transport.calls) == 1

async def test_telemetry_separates_latency_from_wait(tmp_path, fake_time):
    async def slow(model, system, prompt, output_type):
        fake_time.now += 1.5
        return ok()

    _, tel = await call(make("live", tmp_path, fake_time, slow))
    assert (tel.role, tel.model, tel.input_tokens, tel.output_tokens) == ("worker", "m", 10, 5)
    assert (tel.latency_s, tel.wait_s) == (1.5, 0)

async def test_503_backs_off_exponentially_then_raises(tmp_path, fake_time):
    transport = scripted([http(503)] * 6)
    with pytest.raises(ModelHTTPError):
        await call(make("live", tmp_path, fake_time, transport))
    assert fake_time.sleeps == [2, 4, 8, 16, 32]
    assert len(transport.calls) == 6
    assert not list(tmp_path.iterdir())

async def test_backoff_is_capped_and_jittered(tmp_path, fake_time):
    llm = LLM("live", tmp_path, transport=scripted([http(429)] * 7 + [ok()]), min_interval=0,
              sleep=fake_time.sleep, clock=fake_time.clock, jitter=lambda: 0.5, max_retries=7)
    await call(llm)
    assert fake_time.sleeps == [2.5, 4.5, 8.5, 16.5, 32.5, 60.5, 60.5]

async def test_400_is_not_retried(tmp_path, fake_time):
    transport = scripted([http(400), ok()])
    with pytest.raises(ModelHTTPError):
        await call(make("live", tmp_path, fake_time, transport))
    assert len(transport.calls) == 1
    assert fake_time.sleeps == []

@pytest.mark.parametrize(("setting", "bound"), [(None, 3), ("5", 5)])
async def test_concurrency_is_bounded(tmp_path, fake_time, monkeypatch, setting, bound):
    if setting:
        monkeypatch.setenv("MAX_CONCURRENT_LLM_CALLS", setting)
    in_flight, peak = 0, 0

    async def transport(model, system, prompt, output_type):
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        for _ in range(20):
            await asyncio.sleep(0)
        in_flight -= 1
        return ok()

    llm = make("live", tmp_path, fake_time, transport)
    await asyncio.gather(*(call(llm, f"p{i}") for i in range(10)))
    assert peak == bound

@pytest.mark.parametrize(("setting", "gap"), [(None, 4.5), ("2.0", 2.0)])
async def test_request_starts_are_spaced_retries_included(tmp_path, fake_time, monkeypatch, setting, gap):
    if setting:
        monkeypatch.setenv("LLM_MIN_INTERVAL_SEC", setting)
    starts = []

    async def transport(model, system, prompt, output_type):
        starts.append(fake_time.now)
        if len(starts) == 2:
            raise http(429, headers={"retry-after": "1"})
        return ok()

    llm = LLM("live", tmp_path, transport=transport, sleep=fake_time.sleep,
              clock=fake_time.clock, jitter=lambda: 0)
    await asyncio.gather(*(call(llm, f"p{i}") for i in range(4)))
    gaps = [b - a for a, b in pairwise(starts)]
    assert len(starts) == 5
    assert min(gaps) >= gap

async def test_replay_returns_recording_without_transport(tmp_path, fake_time):
    recorded = await call(make("live", tmp_path, fake_time, scripted([ok(7)])))
    transport = scripted([])
    replayed = await call(make("replay", tmp_path, fake_time, transport))
    assert replayed == recorded
    assert transport.calls == []
    assert [p.suffix for p in tmp_path.iterdir()] == [".json"]

async def test_recordings_carry_the_date_they_were_made(tmp_path, fake_time):
    _, live = await call(make("live", tmp_path, fake_time, scripted([ok()])))
    assert live.recorded_on == date.today()
    _, replayed = await call(make("replay", tmp_path, fake_time, scripted([])))
    assert replayed.recorded_on == live.recorded_on


async def test_replay_reports_the_recorded_model(tmp_path, fake_time):
    await call(make("live", tmp_path, fake_time, scripted([ok()])), model="recorded-model")
    _, tel = await call(make("replay", tmp_path, fake_time, scripted([])), model="other-model")
    assert tel.model == "recorded-model"

async def test_replay_of_unknown_prompt_raises(tmp_path, fake_time):
    with pytest.raises(ReplayMiss):
        await call(make("replay", tmp_path, fake_time, scripted([])))

async def test_stale_recording_misses_in_replay_and_is_refetched_in_resume(tmp_path, fake_time):
    await call(make("live", tmp_path, fake_time, scripted([ok()])))
    path = next(tmp_path.iterdir())
    path.write_text(path.read_text(encoding="utf-8").replace('"x"', '"y"'), encoding="utf-8")
    with pytest.raises(ReplayMiss):
        await call(make("replay", tmp_path, fake_time, scripted([])))
    out, _ = await call(make("resume", tmp_path, fake_time, scripted([ok(2)])))
    assert out.x == 2

async def test_resume_calls_only_unrecorded_prompts(tmp_path, fake_time):
    first = make("live", tmp_path, fake_time, scripted([ok(1), http(429)]), max_retries=0)
    await call(first, "a")
    with pytest.raises(ModelHTTPError):
        await call(first, "b")
    transport = scripted([ok(2)])
    second = make("resume", tmp_path, fake_time, transport)
    assert [(await call(second, p))[0].x for p in ("a", "b")] == [1, 2]
    assert transport.calls == ["b"]

async def test_live_overwrites_recording(tmp_path, fake_time):
    for x in (1, 2):
        await call(make("live", tmp_path, fake_time, scripted([ok(x)])))
    out, _ = await call(make("replay", tmp_path, fake_time, scripted([])))
    assert out.x == 2

def test_load_models_defaults_and_environment(monkeypatch):
    assert load_models() == ("google:gemini-3.8-flash", "google:gemini-3.5-flash-lite")
    monkeypatch.setenv("PLANNER_MODEL", "google:a")
    monkeypatch.setenv("WORKER_MODEL", "google:b")
    assert load_models() == ("google:a", "google:b")

async def test_agent_transport_returns_output_and_usage():
    out, input_tokens, output_tokens = await agent_transport(TestModel(), "system", "prompt", Out)
    assert isinstance(out, Out)
    assert input_tokens > 0 and output_tokens > 0


async def test_unusable_output_is_recorded_so_replay_fails_the_same_way(tmp_path, fake_time):
    error = UnexpectedModelBehavior("never matched the schema")
    with pytest.raises(UnexpectedModelBehavior):
        await call(make("live", tmp_path, fake_time, scripted([error])))
    with pytest.raises(UnexpectedModelBehavior, match="never matched"):
        await call(make("replay", tmp_path, fake_time, scripted([])))
    out, _ = await call(make("resume", tmp_path, fake_time, scripted([ok(3)])))
    assert out.x == 3
