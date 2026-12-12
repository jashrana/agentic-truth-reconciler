# Gemini through pydantic-ai, replayed by default

Status: accepted (2026-12-12)

The provider is Google Gemini with `GEMINI_API_KEY`, loaded from `.env` by `python-dotenv` at startup. Calls go through `pydantic-ai`, and `PLANNER_MODEL` and `WORKER_MODEL` environment variables select the models, so switching provider needs no code change. The prefix is `google:`; `google-gla:` does not appear anywhere in the installed `pydantic-ai` 2.81.0.

## Record and replay

By default every model call is answered from `evals/recorded_responses/`, so the benchmark, `pytest` and the Streamlit demo run with no key and no spend. `--live` makes real calls and updates the recordings, including real latency and token counts.

## Models

`PLANNER_MODEL` defaults to `google:gemini-3.8-flash` and `WORKER_MODEL` to `google:gemini-3.5-flash-lite`. If the free daily quota for 3.8 Flash is too small, set `PLANNER_MODEL=google:gemini-3.5-flash-lite` in `.env`.

The first choice, `gemini-2.5-pro` and `gemini-2.5-flash`, was dropped: Google's [deprecations page](https://aistudio.google.com/docs/deprecations) lists both as shut down on 2026-12-01.

## Pacing

At most 3 concurrent calls and at least 4.5 s between requests (about 13 requests a minute), with exponential backoff on HTTP 429 and 503. Parameters are in `CONTEXT.md`.

## Consequences

- Default mode works only once a live run has been recorded and committed.
- A missing recording is an error, never a silent live call.
- Reported latency and token figures describe the recorded live run, and the report must give its date and model IDs.
