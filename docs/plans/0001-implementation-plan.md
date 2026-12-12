# Agentic Truth Reconciler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reconcile financial line items across two sources, classify divergences, answer 50 FinanceBench questions deterministically, and report how well it did.

**Architecture:** A Planner turns the question into keys and a Formula; isolated Workers extract those keys from one source each; pure Python merges, classifies and computes. All model calls go through one record/replay wrapper.

**Tech Stack:** Python 3.12, `uv`, Pydantic v2, `pydantic-ai` 2.81 (Gemini), `sqlite3`, FastAPI, Streamlit + Plotly, pytest, ruff.

**Spec:** `CONTEXT.md` and `docs/adr/0001` to `0007`.

## Global Constraints

- Run everything with `uv run`; add dependencies only with `uv add`. None are expected.
- Use `pathlib.Path`; pass `encoding="utf-8"` on every file read and write; write atomically via `<file>.tmp` + `os.replace`.
- Money is `Decimal`, never `float`.
- Tests run offline with no key and no `.env`.
- Workers receive one source and `Plan.items`: never the question, Formula or sibling output.
- Comparison tolerance 0.5%. Worker dispatch `Semaphore(5)`; LLM calls `MAX_CONCURRENT_LLM_CALLS=3`, `LLM_MIN_INTERVAL_SEC=4.5`.
- Models: `google:gemini-3.8-flash` (planner), `google:gemini-3.5-flash-lite` (workers).
- Each task ends with `uv run ruff check .` and `uv run pytest` exiting 0, then **stop**: list created and modified files and suggest a commit message. Agents never commit, push or switch branches (`CLAUDE.md` Section 6).

## Review Focus

1. Daily quota runs out mid live run: finished recordings survive and `--resume` continues (Task 5).
2. `.env` overrides a model: replay still works from the committed recordings (Task 5).
3. Worker skips or repeats a planned key: invalid claim, not a `SILENT_OMISSION` (Task 6).
4. Planner emits code, a huge exponent or a zero division: that case gets no answer, the run continues (Tasks 2, 7).
5. A review is resolved twice from the UI or API: the second attempt is rejected (Tasks 7, 10).

---

### Task 1: Package skeleton and models

**Files:** Create `src/agentic_truth_reconciler/models.py`, `tests/test_models.py`; modify `pyproject.toml`.

**Produces:** (all Pydantic v2 unless noted)

- `Unit` (USD, USD_THOUSANDS, USD_MILLIONS, USD_BILLIONS, PERCENT, RATIO, COUNT), `Concept` (the 16 values in ADR 0007), `DivergenceType` (4 values): `StrEnum`
- `LineItemSpec(concept, fiscal_period: str matching ^FY\d{4}(Q[1-4])?$, description)` with computed `key`
- `Plan(items: list[LineItemSpec], formula: str, answer_unit: Unit)`; rejects duplicate keys and formula names with no item
- `ClaimDraft(key, value: Decimal|None, unit: Unit|None, source_label, fiscal_period, page_or_section, evidence_quote)`; `Claim(ClaimDraft)` adds `source_id: str`, `invalid: bool = False`
- `WorkerOutput(claims: list[ClaimDraft])`, `ExtractedClaimSet(run_id, source_id, claims: list[Claim])`
- `Source(source_id, source_type: "filing_excerpt"|"synthetic_ledger", content: str)`, `Case(case_id, company, doc_name, question, sources: list[Source])`
- `ItemResult(key, divergence: DivergenceType|None, value: Decimal|None, requires_hitl: bool, claims: list[Claim])`; `value` is in base units
- `CallTelemetry(role, model, latency_s, wait_s, input_tokens, output_tokens)`
- `ReconciliationResult(run_id, case_id, items, formula, answer_unit, answer: Decimal|None, is_provisional: bool, error: str|None, telemetry: list[CallTelemetry])`
- `HITLReviewItem(id: int, run_id, case_id, key, provisional_value: Decimal|None, status: "pending"|"resolved", resolved_value: Decimal|None)`
- `to_base(value: Decimal, unit: Unit) -> Decimal`, `from_base(value: Decimal, unit: Unit) -> Decimal`

- [ ] **Step 1:** Confirm with `git status` that the branch is `feat/reconciliation-engine`, the docs baseline is committed (both done by the user) and `.env` is not listed.
- [ ] **Step 2:** Add to `pyproject.toml`: `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`, `pythonpath = ["."]`, `testpaths = ["tests"]`.
- [ ] **Step 3: Failing tests**

```python
def test_key_is_concept_and_period():
    assert LineItemSpec(concept="capex", fiscal_period="FY2019", description="x").key == "capex_FY2019"

def test_plan_rejects_unplanned_name_and_duplicate_key():
    item = {"concept": "revenue", "fiscal_period": "FY2019", "description": "x"}
    with pytest.raises(ValidationError):
        Plan(items=[item], formula="capex_FY2019", answer_unit="RATIO")
    with pytest.raises(ValidationError):
        Plan(items=[item, item], formula="revenue_FY2019", answer_unit="RATIO")

def test_unit_conversion():
    assert to_base(Decimal("1577"), Unit.USD_MILLIONS) == Decimal("1577000000")
    assert from_base(Decimal("8700000000"), Unit.USD_BILLIONS) == Decimal("8.7")
    assert to_base(Decimal("5"), Unit.PERCENT) == Decimal("0.05")
    assert from_base(Decimal("1.9"), Unit.PERCENT) == Decimal("1.9")  # formula already yields percent
```

- [ ] **Step 4:** Run `uv run pytest tests/test_models.py`. Expected: FAIL, import error.
- [ ] **Step 5:** Implement. Formula names are collected with `ast.walk` over `ast.Name`.
- [ ] **Step 6:** Run tests (PASS) and ruff; report and stop.

### Task 2: Formula evaluator and answer matching

**Files:** Create `src/agentic_truth_reconciler/formula.py`, `tests/test_formula.py`.

**Consumes:** `Unit`, `from_base`.

**Produces:**
- `FormulaError(Exception)`
- `evaluate(formula: str, values: dict[str, Decimal]) -> Decimal`
- `solve(formula: str, base_values: dict[str, Decimal], answer_unit: Unit) -> Decimal`: magnitudes for `capex_*` and `dividends_paid_*`, then `evaluate`, then `from_base`
- `parse_answer(text: str) -> tuple[Decimal, int]` (value, printed decimals)
- `answer_matches(predicted: Decimal|None, truth: str) -> bool`

- [ ] **Step 1: Failing tests**

```python
D = Decimal

@pytest.mark.parametrize("bad", ["__import__('os')", "a.b", "f(1)", "a[0]", "9**9**9", "1/0", "missing", "("])
def test_rejects(bad):
    with pytest.raises(FormulaError):
        evaluate(bad, {"a": D(1)})

def test_arithmetic_and_cagr():
    assert evaluate("(a + b) / 2", {"a": D(1), "b": D(3)}) == 2
    assert abs(evaluate("(b / a) ** 0.5 - 1", {"a": D(100), "b": D(121)}) - D("0.1")) < D("1e-9")

def test_solve_uses_outflow_magnitude_and_rescales():
    values = {"cash_from_operations_FY2020": D("3676000000"), "capex_FY2020": D("-461000000")}
    assert solve("cash_from_operations_FY2020 - capex_FY2020", values, Unit.USD_MILLIONS) == D("3215")

@pytest.mark.parametrize("predicted,truth,ok", [
    ("1.86", "1.9%", True), ("1.84", "1.9%", False),
    ("1580", "$1577.00", True), ("1590", "$1577.00", False), ("-3.7", "-3.7", True),
])
def test_answer_matches(predicted, truth, ok):
    assert answer_matches(D(predicted), truth) is ok
```

- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement with an `ast` whitelist: `+ - * / **`, unary minus, names, numeric constants. Exponent magnitude above 10 is rejected. Every arithmetic, syntax or lookup error becomes `FormulaError`. Match rule: `abs(p - g) <= max(0.005 * abs(g), 0.5 * 10**-decimals)`.
- [ ] **Step 4:** Run tests and ruff; report and stop.

### Task 3: Merger and classifier

**Files:** Create `src/agentic_truth_reconciler/agents/{__init__,merger,classifier}.py`, `tests/test_classifier.py`.

**Consumes:** `Claim`, `ItemResult`, `ExtractedClaimSet`, `to_base`.

**Produces:**
- `classifier.normalize_label(text: str) -> str` (case, whitespace, punctuation)
- `classifier.normalize_period(text: str) -> str`
- `classifier.classify(a: Claim, b: Claim) -> DivergenceType|None` (None if either is invalid)
- `merger.reconcile(primary: ExtractedClaimSet, secondary: ExtractedClaimSet, keys: list[str]) -> list[ItemResult]`: `value` is A's value in base units; `requires_hitl` on `SOURCE_CONFLICT`

- [ ] **Step 1: Failing tests**

```python
def claim(value="100", unit="USD_MILLIONS", label="Total revenue", period="FY2019", **kw):
    return Claim(key="revenue_FY2019", source_id="s", value=value, unit=unit,
                 source_label=label, fiscal_period=period, page_or_section="1",
                 evidence_quote="q", **kw)

@pytest.mark.parametrize("a,b,expected", [
    (claim(), claim(label="Total Revenue:"), "CONFIRMED_MATCH"),
    (claim(), claim(value="100.4"), "CONFIRMED_MATCH"),
    (claim("1.577", "USD_BILLIONS"), claim("1577"), "CONFIRMED_MATCH"),
    (claim(), claim(value=None, unit=None), "SILENT_OMISSION"),
    (claim(), claim(unit="USD_THOUSANDS"), "SCHEMA_DRIFT"),
    (claim(), claim(value="105"), "SOURCE_CONFLICT"),
    (claim(), claim(label="Net operating receipts"), "SCHEMA_DRIFT"),
    (claim(), claim(period="FY2018"), "SCHEMA_DRIFT"),
    (claim(value=None, unit=None), claim(), "SOURCE_CONFLICT"),
    (claim(invalid=True), claim(), None),
])
def test_classify(a, b, expected):
    assert classify(a, b) == expected

@pytest.mark.parametrize("raw,expected", [
    ("FY 2019", "FY2019"), ("2019", "FY2019"), ("fiscal 2019", "FY2019"), ("FY19", "FY2019"),
    ("Q4 2019", "FY2019Q4"), ("fiscal year ended January 26, 2019", "FY2019"),
])
def test_normalize_period(raw, expected):
    assert normalize_period(raw) == expected
```

Plus `test_reconcile_marks_conflict`: conflicting sets give `value == Decimal("100000000")` and `requires_hitl is True`.

- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement the rules of ADR 0004 in table order.
- [ ] **Step 4:** Run tests and ruff; report and stop.

### Task 4: Gold data and benchmark builder

**Files:** Rewrite `scripts/prepare_financebench.py`; create `evals/dataset/authored.json`, `tests/test_prepare.py`, `docs/gold-review.md` (generated); generate `evals/dataset/{clean_split,dirty_split,gold_labels}.json`.

**Consumes:** `solve`, `answer_matches`, `Case`, `Concept`, `DivergenceType`.

**Produces:**
- `authored.json`: list of `{case_id, answer_unit, formula, rows: [{concept|null, fiscal_period, label, value, unit, page}]}`
- `check_case(record: dict, case: dict) -> list[str]`: Self-Check failure, or a row whose label or printed number is not in the evidence
- `perturb(rows, used_keys: list[str], kind: DivergenceType, rng) -> tuple[list[dict], str]` (new rows, perturbed key)
- `build(records, authored, out_dir: Path, review_path: Path, seed: int = 42) -> list[str]` (problems)
- Ledger source content: one line per row, `label | value | unit | fiscal_period | source_doc_id`
- `gold_labels.json`: `{case_id: {split, answer, answer_unit, formula, items: {key: {A, B|null, expected_divergence}}}}`

- [ ] **Step 1: Failing tests** on 50 generated fake records:

```python
def test_split_balance(built):
    clean, dirty, gold = built
    assert (len(clean), len(dirty)) == (25, 25)
    kinds = Counter(i["expected_divergence"] for g in gold.values() for i in g["items"].values())
    assert sorted(kinds[k] for k in ("SOURCE_CONFLICT", "SILENT_OMISSION", "SCHEMA_DRIFT")) == [8, 8, 9]

def test_splits_leak_nothing(built):
    cases = built[0] + built[1]
    for case in cases:  # questions say "Answer in ...", so check structure and ledger text, not the whole case
        assert set(case) == {"case_id", "company", "doc_name", "question", "sources"}
    ledgers = " ".join(c["sources"][1]["content"] for c in cases).lower()
    for word in ("expected", "formula", "answer", "discrepancy", "omitted", "perturb"):
        assert word not in ledgers
```

Plus: conflict shifts the value by 3-7% even after rounding; omission removes exactly one used row; drift keeps the printed number and changes the label or `USD_MILLIONS` to `USD_THOUSANDS`; `check_case` reports a wrong formula and a label absent from the evidence.

- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement. Use one `random.Random(seed)`; rename synonyms are a hand-written `dict[Concept, str]`.
- [ ] **Step 4:** Run tests and ruff; report and stop.
- [ ] **Step 5:** Draft all 50 cases in `authored.json` from the FinanceBench evidence (ADR 0006): labels verbatim, values as printed with sign, every Formula input, plus 2-4 other rows from the same statement.
- [ ] **Step 6:** Run `uv run python scripts/prepare_financebench.py`. Expected: 25 clean, 25 dirty, problems listed per case. Never bend a value to pass; list unresolved cases at the top of `docs/gold-review.md` with the reason.
- [ ] **Step 7: STOP for human review** of `docs/gold-review.md` (per case: question, answer, computed, pass/fail, rows). Apply corrections, rebuild, report and stop.

### Task 5: LLM wrapper (replay, pacing, backoff)

**Files:** Create `src/agentic_truth_reconciler/llm.py`, `tests/test_llm.py`.

**Consumes:** `CallTelemetry`.

**Produces:**
- `LLM(mode: "replay"|"live"|"resume", record_dir: Path, transport=gemini_transport, max_concurrent=3, min_interval=4.5, sleep=asyncio.sleep, clock=time.monotonic, jitter=random.random)`
- `await LLM.call(role, model, system, prompt, output_type: type[T]) -> tuple[T, CallTelemetry]`
- `Transport = async (model, system, prompt, output_type) -> tuple[T, input_tokens, output_tokens]`; the default wraps `pydantic_ai.Agent(model, output_type=..., system_prompt=...)`, reading `result.output` and `result.usage`
- `load_models(mode, record_dir) -> tuple[str, str]` (planner, worker)
- `ReplayMiss(Exception)`
- Recording: `<record_dir>/<sha256 of [model, system, prompt, output_type name]>.json`; `manifest.json` holds both model IDs

- [ ] **Step 1: Failing tests** with a fake clock whose `sleep` advances it:

```python
async def test_429_honors_retry_after(tmp_path, fake_time):
    replies = [ModelHTTPError(429, "m", headers={"retry-after": "7"}), (Out(x=1), 10, 5)]
    llm = LLM("live", tmp_path, transport=scripted(replies), min_interval=0,
              sleep=fake_time.sleep, clock=fake_time.clock, jitter=lambda: 0)
    out, tel = await llm.call("worker", "m", "s", "p", Out)
    assert out.x == 1 and 7 in fake_time.sleeps and tel.wait_s >= 7 and tel.latency_s < 7
```

Plus, one test each:
- live then replay returns identical output and telemetry without calling the transport
- replay of an unknown prompt raises `ReplayMiss`
- 503 backs off 2, 4, 8, 16, 32 s and raises after 6 calls
- 400 is not retried
- 10 concurrent calls never exceed 3 in flight
- request starts are at least 4.5 s apart, retries included
- after a failed run, `resume` calls the transport only for unrecorded prompts
- with `WORKER_MODEL` set in the environment, `load_models("replay", dir)` still returns the manifest's IDs

- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement. Delay is `min(60, 2 * 2**attempt) + jitter()`, or `Retry-After` seconds when numeric. `wait_s` covers semaphore, pacing and backoff; `latency_s` covers only the successful request. Live modes read `MAX_CONCURRENT_LLM_CALLS`, `LLM_MIN_INTERVAL_SEC`, `PLANNER_MODEL`, `WORKER_MODEL`.
- [ ] **Step 4:** Run tests and ruff; report and stop.

### Task 6: Planner, worker, dispatcher

**Files:** Create `src/agentic_truth_reconciler/orchestrator/{__init__,planner,dispatcher}.py`, `src/agentic_truth_reconciler/agents/worker.py`, `tests/test_extraction.py`.

**Consumes:** `LLM.call`, `Plan`, `WorkerOutput`, `ExtractedClaimSet`, `Source`, `LineItemSpec`.

**Produces:**
- `await planner.plan(llm, model, question) -> tuple[Plan, CallTelemetry]`
- `worker.quote_ok(quote: str, content: str) -> bool`
- `await worker.extract(llm, model, run_id, source, items) -> tuple[ExtractedClaimSet, list[CallTelemetry]]`
- `await dispatcher.dispatch(llm, model, run_id, sources, items, scratch_root=Path(".scratch")) -> tuple[list[ExtractedClaimSet], list[CallTelemetry]]`

- [ ] **Step 1: Failing tests** with a `FakeLLM` that returns queued outputs and records prompts:
  - `quote_ok("net  revenue 5", "net\nrevenue 5")` is true; a changed digit is false
  - a bad quote triggers exactly one retry naming the failed key, then `invalid=True`
  - a missing or duplicated key is retried the same way and ends `invalid=True`, never `value=None, invalid=False`
  - `value=None` with no quote is valid
  - no worker prompt contains the question, the formula or the `run_id`
  - dispatch writes `<tmp>/<run_id>/worker_<source_id>.json` for each source and leaves no `.tmp`
  - a claim that passed only on the retry has `attempts == 2`; the others have `attempts == 1` (add `attempts: int = 1` to `Claim` in `models.py`)
  - a claim with a value but no unit ends `invalid=True`
- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement. The planner system prompt lists the `Concept` values, the key format, the units, and asks for a percent formula to include `* 100`. The worker prompt asks for one claim per key, label and value as printed, a verbatim quote, and null when absent. Prompts carry no timestamps or IDs, so replay keys stay stable.
- [ ] **Step 4:** Run tests and ruff; report and stop.

### Task 7: Pipeline, audit trail and HITL queue

**Files:** Create `src/agentic_truth_reconciler/store.py`, `src/agentic_truth_reconciler/orchestrator/pipeline.py`, `src/agentic_truth_reconciler/api.py`, `tests/test_pipeline.py`.

**Consumes:** `plan`, `dispatch`, `reconcile`, `solve`.

**Produces:**
- `await pipeline.run_case(case: Case, llm, models: tuple[str, str], run_id: str, scratch_root=Path(".scratch")) -> ReconciliationResult`
- `pipeline.compute(result: ReconciliationResult) -> ReconciliationResult` (answer from item values; sets `error` instead of raising)
- `Store(path: Path)`: `save_result(result)`, `load_result(run_id)`, `pending_reviews() -> list[HITLReviewItem]`, `resolve(review_id: int, value: Decimal, unit: Unit) -> ReconciliationResult`, `log(run_id, event, payload: dict)`
- Tables: `results`, `reviews`, `audit`. `run_id` is `<timestamp>_<case_id>`, one per case.

- [ ] **Step 1: Failing tests**
  - conflict case: answer comes from A, `is_provisional`, exactly one pending review
  - `resolve` changes the answer, clears `is_provisional`, writes an audit row
  - resolving again raises `ValueError`; an unknown ID raises `KeyError`
  - omission and drift cases: not provisional, no review
  - A missing a value: `answer is None`, review created
  - zero division: `answer is None`, `error` set, no exception
- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement with stdlib `sqlite3`; results are stored as `model_dump_json()`. `resolve` updates the item value and reruns `compute`.
- [ ] **Step 4:** Run tests and ruff; report and stop.

### Task 8: Metrics and benchmark runner

**Files:** Create `evals/__init__.py`, `evals/metrics.py`, `evals/run.py`, `tests/test_metrics.py`.

**Consumes:** `ReconciliationResult`, gold JSON, `answer_matches`, `run_case`.

**Produces:**
- `prf(expected: dict, predicted: dict) -> dict[str, dict]` (precision, recall, f1, support per type)
- `attribute(result, gold_case: dict) -> str|None`
- `speedup(results) -> tuple[float, float]` (sequential s, parallel s)
- `score(results, gold) -> dict`, `render_markdown(report: dict) -> str`
- CLI: `uv run python -m evals.run [--live | --resume] [--case ID]`, writing `evals/reports/report.{json,md}`

- [ ] **Step 1: Failing tests**
  - a planned item missing from a type counts as a false negative
  - `attribute` order: gold key not planned gives `FORMULA_ERROR`; wrong or invalid claim gives `EXTRACTION_ERROR`; wrong divergence or value gives `RECONCILIATION_ERROR`; wrong answer only gives `FORMULA_ERROR`; all correct gives `None`
  - planner 2 s and workers 3 s, 5 s give `speedup == (10, 7)`
  - the Markdown contains `synthetic`, `model-assisted`, `8-9`, `computed from recorded latencies` and the printed-rounding note (`0.01` accepts `0.005`-`0.015`); it names the two cases the strict rule cannot score, `financebench_id_04980` (`$4.60` vs 4.6250) and `financebench_id_05718` (`$0.40` vs 0.3890), for a 96% oracle ceiling
- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement. Report P/R/F1 pooled over 50 cases and, separately, on `dirty_split` alone. Percentiles use `statistics.quantiles`. A case that raises is recorded as failed and the run continues, except quota exhaustion, which stops with a message to use `--resume`.
- [ ] **Step 4:** Run tests and ruff; report and stop.

**Addition A: passage ranking.** Create `evals/retrieval.py`, `tests/test_retrieval.py`.
**Produces:** `rank(query: str, pages: list[str]) -> list[int]` (BM25, stdlib only, deterministic ties), `mrr_at_5(ranked, gold: set[int]) -> float`, `ndcg_at_5(ranked, gold: set[int]) -> float`.

- [ ] Failing tests on hand-computed values: the only relevant page ranked 2nd gives MRR 0.5 and NDCG `1 / log2(3)`; none in the top 5 gives 0; two relevant pages ranked 1st and 2nd give NDCG 1; equal scores keep page order.
- [ ] Implement. Then a script step: download the source filings (44 PDFs) into `data/filings/` (git-ignored), extract page text with `pypdf`, rank all pages of each filing against the question, and write `evals/reports/retrieval.json` (committed, so the report needs no download). Confirm on 3 cases whether `evidence_page_num` is 0- or 1-based by matching page text before scoring.
- [ ] The report states that the ranker is measured on its own: the pipeline is handed the gold pages.

**Addition B: grounding and routing metrics.** In `evals/metrics.py`.

- [ ] **Citation Grounding Rate:** share of claims with a value that pass the quote check on the first attempt, and the share that pass after retry.
- [ ] **HITL Routing Precision:** share of `requires_hitl` items whose gold `expected_divergence` is not `CONFIRMED_MATCH`. Test both with hand-built results, including the empty case (reported as n/a, not 0).

**Addition C: naive baseline.** Create `evals/baseline.py`, `tests/test_baseline.py`.
**Produces:** `await run_baseline(case: Case, llm, model) -> BaselineOutput(answer: Decimal | None, divergences: list[DivergenceType])`: one call with the question and both sources, on the planner model, through the same record/replay wrapper.

- [ ] Failing tests: the prompt holds both sources; answers are scored with `answer_matches`.
- [ ] The report compares pipeline and baseline on answer accuracy and on conflict detection **per case** (the baseline has no line-item keys): a dirty case counts as detected if the right type is raised; a clean case raising anything is a false alarm. Report the numbers as measured, including if the baseline wins.

### Task 9: Live recording

**Files:** Generate `evals/recorded_responses/`, `evals/reports/`; modify `evals/metrics.py` (price table).

Needs the real key. About 200 calls including the baseline, so at least 15 minutes of pacing; about 100 of them go to the planner model, so check its daily quota.

- [ ] **Step 1:** Read current list prices at `https://aistudio.google.com/docs/pricing` and add them, with the date, as `PRICES` in `evals/metrics.py`; test that cost for 1M input tokens equals the listed price. Check your daily limits in AI Studio; if 3.8 Flash is under 50 requests, set `PLANNER_MODEL` to Flash-Lite.
- [ ] **Step 2:** `uv run python -m evals.run --live --case <one id>`. Expected: one result, valid structured output, recordings written. Fix any schema Gemini rejects before continuing.
- [ ] **Step 3:** `uv run python -m evals.run --resume`. Expected: 50 cases. If quota stops it, rerun the next day.
- [ ] **Step 3b:** `uv run python -m evals.retrieval --resume` records the table-of-contents choices (50 calls, worker model; see ADR 0008), then rerun `uv run python -m evals.run` so the report picks them up.
- [ ] **Step 4:** Unset the key and run `uv run python -m evals.run`. Expected: identical metrics, no `ReplayMiss`.
- [ ] **Step 5:** Confirm no recording contains the key; list recordings and report for the user to commit.

### Task 10: UI and README

**Files:** Create `ui/app.py`, `tests/test_ui.py`; modify `README.md`.

**Consumes:** `Store`, `run_case`, `LLM`, report JSON.

**Built in Task 7:** `create_app(store: Store) -> FastAPI` with `GET /reviews`, `GET /results/{run_id}`, `POST /reviews/{id}/resolve` (`{value, unit}`); database at `data/reconciler.db`.

- [ ] **Step 1: Failing tests:** `AppTest.from_file("ui/app.py").run()` raises no exception with no key set.
- [ ] **Step 2:** Run; expected FAIL.
- [ ] **Step 3:** Implement. The UI calls `Store` and `run_case` directly in replay mode: pick a case, see claims with quotes, divergences and answer, resolve a review and watch the answer change; a second tab plots the report with Plotly.
- [ ] **Step 4:** README: what it does, run commands, the synthetic-ledger and model-assisted-gold disclosures, FinanceBench attribution. Check the dataset licence on its Hugging Face page before publishing the repository.
- [ ] **Step 5:** `uv run streamlit run ui/app.py`, resolve one conflict by hand, then run tests and ruff; report and stop.

**Addition D: interview walkthrough.** Create `notebooks/architecture_and_eval_walkthrough.ipynb`.

- [ ] `uv add --dev ipykernel nbconvert kaleido`.
- [ ] Contents: architecture flow diagram, a step-by-step trace of one conflict case, benchmark charts, error-attribution breakdown, pipeline vs. baseline table. Everything runs in replay, with no key.
- [ ] GitHub strips notebook JavaScript, so save Plotly charts as static PNG output (kaleido needs a local Chrome). Keep the Mermaid diagram in `README.md` too, in case GitHub does not render it inside the notebook.
- [ ] Verify: `uv run jupyter nbconvert --to notebook --execute --inplace notebooks/architecture_and_eval_walkthrough.ipynb` exits 0, and the pushed notebook is checked on GitHub by the user.
