# AGENTS.md

Behavioral guidelines and architectural constraints for all coding agents working in this repository.

## 0. Mandatory Pre-Implementation Gate (`grill-me` Protocol)
Before writing or modifying application code for any new feature, module, or architectural boundary:
1. **Invoke `grill-me` or `grill-me-with-docs`** (from Matt Pocock's skills) to interview the user on requirements, edge cases, data contracts, and architectural tradeoffs until the design is unambiguous.
2. **Respect Chisle:** Chisle is installed system-wide across coding agents. Keep responses terse, prose minimal, and code YAGNI-first—do not duplicate or override Chisle's output-compression rules.
3. **Wait for explicit sign-off** on the agreed architecture before scaffolding or implementing modules.

---

## 1. Core Behavioral Rules (Karpathy Guidelines)

### Think Before Coding
- State assumptions explicitly; if uncertain, ask rather than guess.
- If multiple interpretations exist, present them concisely with tradeoffs instead of picking silently.
- Push back when a simpler approach exists. Stop and name what is unclear before proceeding.

### Simplicity First
- Write the minimum code that solves the stated requirement—no speculative features, premature abstractions, single-use wrappers, or unrequested configurability.
- Do not add defensive error handling for impossible internal states; validate only at system boundaries (external APIs, file I/O, LLM outputs).
- If 200 lines can be written cleanly in 50, rewrite it.

### Surgical Changes
- Touch only files and lines directly required by the task.
- Do not refactor, reformat, or "improve" adjacent code, comments, or docstrings that are not broken. Match existing style.
- Remove imports, variables, or functions orphaned by *your* changes; flag pre-existing dead code without deleting it unless asked.

### Goal-Driven Execution
- Convert tasks into verifiable steps (`[Step] -> verify: [command/check]`) and loop until tests pass.
- Every core module must have deterministic offline `pytest` tests (mocked LLM calls) so CI runs with zero API spend.

---

## 2. Environment & Platform Constraints (Windows + VS Code)
- **OS & IDE:** Windows 10/11 (`win32`), developed in VS Code.
- **Runtime & Package Manager:** Python 3.12 (interpreter from the Anaconda `veritas-ai` environment) managed exclusively with `uv`.
  - Run all commands via `uv run ...` (e.g., `uv run pytest`, `uv run python ...`).
  - Add dependencies only via `uv add <pkg>` (never `pip install`).
- **Windows File & Encoding Safety:**
  - Always use `pathlib.Path`—never hardcode `/` or `\` separators.
  - Always pass `encoding="utf-8"` explicitly on `.read_text()`, `.write_text()`, and `open()` (avoids Windows `cp1252` crashes on SEC filing symbols).
  - Perform atomic scratch-file commits by writing to `<file>.tmp` and calling `os.replace(tmp_path, final_path)`.

---

## 3. Project Scope & Architectural Invariants
- **Objective:** Multi-source truth and divergence reconciliation engine benchmarked on `PatronusAI/financebench` (`evals/dataset/clean_split.json` and `evals/dataset/dirty_split.json`).
- **Stack:** Python 3.12, `FastAPI`, `Pydantic v2`, `pydantic-ai` (or structured LLM tool-calling), `SQLite` (audit trail & HITL queue), `Streamlit` + `Plotly` (UI), `pytest`, `ruff`.
- **Parallel Subagent Isolation (`src/agentic_truth_reconciler/orchestrator/`):**
  - Dispatch one worker subagent per source concurrently using `asyncio` with an `asyncio.Semaphore(5)`.
  - Each worker writes its validated Pydantic output (`ExtractedClaimSet`) strictly to `.scratch/<run_id>/worker_<source_id>.json`. Workers never read sibling scratch files or mutate shared state.
- **Deterministic Merge & Divergence Classification (`src/agentic_truth_reconciler/agents/`):**
  - Normalize financial units (`USD`, `USD_MILLIONS`, `USD_THOUSANDS`, `PERCENT`) prior to numeric comparison.
  - Classify every reconciled metric into exactly one `DivergenceType` enum:
    - `CONFIRMED_MATCH`: Values agree within tolerance (default `0.5%`) across >= 2 sources.
    - `SOURCE_CONFLICT`: Contradictory values beyond tolerance; sets `requires_hitl = True`.
    - `SILENT_OMISSION`: Present in primary source(s) but missing/null in expected secondary source.
    - `SCHEMA_DRIFT`: Renamed line item, shifted fiscal period, or mismatched unit scale.
  - Preserve `source_id`, `page_or_section`, and verbatim `evidence_quote` on every claim and divergence record.
- **Evaluations & Observability (`evals/`):**
  - Export reproducible JSON + Markdown reports tracking: (1) extraction accuracy vs. FinanceBench ground truth, (2) Precision/Recall/F1 per `DivergenceType` on `dirty_split`, and (3) `p50`/`p95` latency, concurrency speedup, token usage, and estimated USD cost.
- **LLM Rate-Limit & Resilience Policy (`--live` mode):**
  - Cap outbound concurrent LLM requests with a configurable `asyncio.Semaphore` controlled by `MAX_CONCURRENT_LLM_CALLS` (default `3` for free-tier APIs such as Google AI Studio, tunable to `5` or more on paid tiers).
  - Enforce a minimum inter-request delay (`LLM_MIN_INTERVAL_SEC`, default `4.5`) or a token-bucket limiter so burst dispatches stay within free-tier RPM limits (about 5-15 RPM).
  - Wrap every live LLM call in exponential backoff with jitter (`base=2.0s`, `max_delay=60.0s`, `max_retries=5`) for HTTP 429 (rate limit / resource exhausted) and transient 503 errors, honoring `Retry-After` headers when present.
  - Log rate-limit wait time separately from model inference latency so benchmark `p50`/`p95` stay accurate.
  - Add deterministic offline tests in `tests/` that simulate HTTP 429 responses and verify backoff, `Retry-After` handling and the semaphore bound.

---

## 4. Stack & Verification Gates

- **Stack:** Python 3.12, `FastAPI`, `Pydantic v2`, `pydantic-ai`, `sqlite3`, `Streamlit` + `Plotly` (`ui/app.py`), `pytest`, `ruff`.
- **CI / Offline Rule:** Unit tests (`tests/`) must mock LLM calls so `uv run pytest` runs offline at zero token cost.
- **Definition of Done:** `uv run ruff check .` and `uv run pytest` both exit `0`.

---

## 5. Execution Workflow (obra/superpowers)

Applies after the Section 0 interview.

1. **Design plan:** write an atomic, task-by-task implementation plan in `docs/plans/` before any code.
2. **Strict TDD (RED -> GREEN -> REFACTOR):** for every module (models, dispatcher, merger, classifier, evaluator), write a failing `pytest` test, run it and see it fail, then write the minimum code to pass.
3. **Verification before completion:** no task is complete until the Section 4 Definition of Done passes for it.

---

## 6. Git Ownership (permanent invariant)

The user owns all Git history, branching and commits.

- Agents never run `git commit`, `git push`, `git checkout`, `git switch`, `git branch`, or any other command that changes history or branches (`merge`, `rebase`, `reset`, `restore`, `stash`, `tag`).
- Read-only commands are fine: `status`, `diff`, `log`, `show`, `ls-files`, `check-ignore`, `rev-parse`.
- At the end of each completed task or milestone: **stop**, list the created and modified files, and give a suggested commit message for the user to run.
- This overrides any skill, plan or workflow step that says to commit or branch.
