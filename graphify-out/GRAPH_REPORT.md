# Graph Report - agentic-truth-reconciler  (2026-12-15)

## Corpus Check
- 316 files · ~92,477 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .toml 1, .ipynb 1)

## Summary
- 759 nodes · 1944 edges · 30 communities (28 shown, 2 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 239 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Dashboard and API Tests
- Retrieval and Embeddings
- Eval Metrics
- Helix RAG Retriever
- LLM Transport Tests
- Gold Dataset Prep
- Extraction Pipeline
- STAIR Retriever
- Formula Evaluator
- Single-Prompt Baseline
- Benchmark Runner
- Planner
- Source Worker
- Plan-Dispatch Design (ADR 0003)
- Divergence Classifier
- Merger and Models
- Domain Glossary
- LLM Rate-Limit and Replay
- Gold Review (ADR 0006)
- Metrics and Attribution
- Divergence Rules (ADR 0004)
- Agent Workflow Rules
- Dispatcher
- Retrieval Comparison (ADR 0008)
- Charts Tests
- Classifier Tests
- Plotly Charts
- Scope and Second Source
- Project Root

## God Nodes (most connected - your core abstractions)
1. `Unit` - 32 edges
2. `Store` - 29 edges
3. `score()` - 20 edges
4. `create_app()` - 20 edges
5. `Case` - 20 edges
6. `CallTelemetry` - 20 edges
7. `result()` - 20 edges
8. `HelixRAGRetriever` - 19 edges
9. `main()` - 18 edges
10. `DivergenceType` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Parallel Subagent Isolation (scratch files, Semaphore(5))` --semantically_similar_to--> `Worker Isolation Invariant`  [INFERRED] [semantically similar]
  AGENTS.md → docs/adr/0003-plan-then-dispatch-schema.md
- `Read Before Quoting Numbers (caveats)` --semantically_similar_to--> `Read This First (report caveats)`  [INFERRED] [semantically similar]
  README.md → evals/reports/report.md
- `Repository Layout` --semantically_similar_to--> `Package Layout (orchestrator/, agents/, evals/, ui/)`  [INFERRED] [semantically similar]
  README.md → docs/adr/0007-taxonomy-metrics-and-layout.md
- `Latency and Speedup (1.12x)` --references--> `Amendments to ADR 0003 and 0004 (answer_unit, magnitudes, speedup, --resume)`  [INFERRED]
  evals/reports/report.md → docs/adr/0007-taxonomy-metrics-and-layout.md
- `BaselineOutput` --uses--> `DivergenceType`  [INFERRED]
  evals/baseline.py → src/agentic_truth_reconciler/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Four DivergenceType classes** — context_confirmed_match, context_source_conflict, context_silent_omission, context_schema_drift [EXTRACTED 1.00]
- **Plan, extract, reconcile, compute pipeline** — context_planner, context_worker, context_claim, docs_adr_0004_divergence_rules_and_provisional_fallback_first_match_rules, context_formula, context_hitl_review_item [INFERRED 0.85]
- **Four retrieval methods compared** — docs_adr_0008_retrieval_comparison_flat_bm25, docs_adr_0008_retrieval_comparison_helixdb_dense, docs_adr_0008_retrieval_comparison_helixdb_hybrid, docs_adr_0008_retrieval_comparison_stair_inspired [EXTRACTED 1.00]

## Communities (30 total, 2 thin omitted)

### Community 0 - "Dashboard and API Tests"
Cohesion: 0.06
Nodes (53): ReconciliationResult, Unit, compute(), Store, audit_events(), changed(), content(), FakeLLM (+45 more)

### Community 1 - "Retrieval and Embeddings"
Cohesion: 0.05
Nodes (35): fastembed_embedders(), main(), pages_of(), _write(), main(), _read(), run_benchmark(), _stop_if_hopeless() (+27 more)

### Community 2 - "Eval Metrics"
Cohesion: 0.06
Nodes (55): _accuracy(), attribute(), _claim_matches(), cost(), _detection(), _fraction(), _gold_value(), grounding() (+47 more)

### Community 3 - "Helix RAG Retriever"
Cohesion: 0.05
Nodes (36): chunks(), HelixRAGRetriever, rrf(), benchmark(), gold_pages(), mrr_at_5(), ndcg_at_5(), rank() (+28 more)

### Community 4 - "LLM Transport Tests"
Cohesion: 0.13
Nodes (32): agent_transport(), call(), clean_env(), fake_time(), FakeTime, http(), make(), ok() (+24 more)

### Community 5 - "Gold Dataset Prep"
Cohesion: 0.11
Nodes (26): build(), _case_record(), check_case(), compute(), _gold_row(), key_of(), main(), perturb() (+18 more)

### Community 6 - "Extraction Pipeline"
Cohesion: 0.13
Nodes (22): draft(), extract(), FakeLLM, output(), source(), test_absent_value_needs_no_quote(), test_bad_quote_is_retried_once_for_that_key_then_invalid(), test_claim_that_passes_on_retry() (+14 more)

### Community 7 - "STAIR Retriever"
Cohesion: 0.15
Nodes (13): expand(), _headings(), _item_title(), parse_toc(), retrieve(), Section, _statement_title(), test_a_document_without_headings_is_one_section() (+5 more)

### Community 8 - "Formula Evaluator"
Cohesion: 0.14
Nodes (14): evaluate(), walk(), FormulaError, parse_answer(), solve(), test_a_formula_that_overwhelms_the_parser_is_a_formula_error(), test_a_literal_too_big_for_a_float_is_not_an_answer(), test_answer_matches() (+6 more)

### Community 9 - "Single-Prompt Baseline"
Cohesion: 0.17
Nodes (7): BaselineOutput, run_baseline(), LLM, CallTelemetry, test_one_call_sees_the_question_and_both_sources(), call(), call()

### Community 10 - "Benchmark Runner"
Cohesion: 0.18
Nodes (10): bench(), cases(), events(), FailingLLM, fake_run(), test_a_stopped_run_keeps_the_old_database(), test_full_runs_start_with_a_clean_database(), test_hopeless_errors_stop_the_run() (+2 more)

### Community 11 - "Planner"
Cohesion: 0.18
Nodes (11): Concept, Plan, plan(), test_a_claim_value_with_a_huge_exponent_is_refused(), test_a_formula_of_a_thousand_characters_is_not_a_plan(), test_claim_requires_source_and_defaults_to_valid(), test_concept_list_is_closed(), test_ids_that_name_files_cannot_hold_path_characters() (+3 more)

### Community 12 - "Source Worker"
Cohesion: 0.20
Nodes (10): _by_key(), extract(), _problem(), _prompt(), quote_ok(), value_in_quote(), Claim, ClaimDraft (+2 more)

### Community 13 - "Plan-Dispatch Design (ADR 0003)"
Cohesion: 0.19
Nodes (12): Claim, Concept (closed enum), Line-Item Key, Plan, Planner, Worker, ADR 0003: Plan Then Dispatch Schema, Pydantic Contracts (Unit, LineItemSpec, Plan, Claim, ExtractedClaimSet) (+4 more)

### Community 14 - "Divergence Classifier"
Cohesion: 0.18
Nodes (8): _misread_wording(), classify(), _close(), _differ(), normalize_label(), normalize_period(), DivergenceType, test_normalize_label()

### Community 15 - "Merger and Models"
Cohesion: 0.20
Nodes (7): reconcile(), ExtractedClaimSet, from_base(), HITLReviewItem, ItemResult, to_base(), test_unit_conversion()

### Community 16 - "Domain Glossary"
Cohesion: 0.19
Nodes (15): CONTEXT.md (glossary), Case, Clean Split, Dirty Split, HITL Review Item, HITL Routing Precision, Line Item, Perturbation (+7 more)

### Community 17 - "LLM Rate-Limit and Replay"
Cohesion: 0.21
Nodes (10): Live Run, Live Run Limits (MAX_CONCURRENT_LLM_CALLS, LLM_MIN_INTERVAL_SEC, backoff), Replay, ADR 0005: LLM Provider and Replay, Google Gemini via pydantic-ai, Model Defaults (gemini-3.8-flash planner, gemini-3.5-flash-lite worker), Pacing (3 concurrent, 4.5 s, backoff on 429/503), Review Focus (quota, env override, skipped key, bad formula, double resolve) (+2 more)

### Community 18 - "Gold Review (ADR 0006)"
Cohesion: 0.24
Nodes (9): Gold Label, Self-Check, ADR 0006: Gold Dataset Authoring, Gold Data Review, Per-case gold entries (question, formula, split, ledger rows), Self-Check failures (id_04980, id_05718), Benchmark Report, Cases with an Error (+1 more)

### Community 19 - "Metrics and Attribution"
Cohesion: 0.24
Nodes (11): Baseline (single-prompt), Citation Grounding Rate, Error Attribution (first failing stage), EXTRACTION_ERROR, FORMULA_ERROR, RECONCILIATION_ERROR, Evidence Quote Substring Verification, Quote Verification Failures (retry once, then EXTRACTION_ERROR) (+3 more)

### Community 20 - "Divergence Rules (ADR 0004)"
Cohesion: 0.29
Nodes (9): CONFIRMED_MATCH, Filing Excerpt (Source A), Provisional, SCHEMA_DRIFT, SILENT_OMISSION, SOURCE_CONFLICT, ADR 0004: Divergence Rules and Provisional Fallback, First-Match Divergence Rules (+1 more)

### Community 21 - "Agent Workflow Rules"
Cohesion: 0.27
Nodes (5): Definition of Done (ruff + pytest), Implementation Plan 0001, Global Constraints (uv, pathlib, Decimal, offline tests), Task 1: Package skeleton and models, Task 2: Formula evaluator and answer matching

### Community 22 - "Dispatcher"
Cohesion: 0.24
Nodes (4): LineItemSpec, dispatch(), run(), test_key_is_concept_and_period()

### Community 23 - "Retrieval Comparison (ADR 0008)"
Cohesion: 0.29
Nodes (9): ADR 0008: Retrieval Comparison, Flat BM25 retrieval, HelixDB dense vector retrieval, HelixDB hybrid retrieval (reciprocal rank fusion), Local embeddings (fastembed, bge-small-en-v1.5), STAIR-inspired table-of-contents selection, STAIR (Kumar et al., arXiv:2609.03874), Retrieval Results (MRR@5, NDCG@5, Recall@5) (+1 more)

### Community 24 - "Charts Tests"
Cohesion: 0.24
Nodes (3): test_accuracy_figure_is_percent_of_cases_for_both_systems(), test_retrieval_figure_has_one_bar_group_per_method(), values()

### Community 25 - "Classifier Tests"
Cohesion: 0.40
Nodes (8): absent(), claim(), merged(), test_classify(), test_normalize_period(), test_reconcile_has_no_value_without_source_a(), test_reconcile_orders_by_requested_keys(), test_reconcile_takes_source_a_value()

### Community 26 - "Plotly Charts"
Cohesion: 0.39
Nodes (6): attribution(), f1_by_type(), _figure(), pipeline_vs_baseline(), retrieval(), _share()

### Community 27 - "Scope and Second Source"
Cohesion: 0.29
Nodes (5): Formula, Reconciled Value, ADR 0001: Second Source Design, Real XBRL companyfacts option (rejected), ADR 0002: Scope and Deterministic Computation

## Knowledge Gaps
- **5 isolated node(s):** `agentic-truth-reconciler`, `Definition of Done (ruff + pytest)`, `Real XBRL companyfacts option (rejected)`, `ADR 0006: Gold Dataset Authoring`, `Local embeddings (fastembed, bge-small-en-v1.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 170 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Unit` connect `Dashboard and API Tests` to `Retrieval and Embeddings`, `Eval Metrics`, `Gold Dataset Prep`, `Extraction Pipeline`, `Formula Evaluator`, `Planner`, `Source Worker`, `Merger and Models`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Unit` (e.g. with `_gold_value()` and `compute()`) actually correct?**
  _`Unit` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `agentic-truth-reconciler`, `Definition of Done (ruff + pytest)`, `Real XBRL companyfacts option (rejected)` to the rest of the system?**
  _5 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dashboard and API Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.056179775280898875 - nodes in this community are weakly interconnected._
- **Why does `HelixRAGRetriever` connect `Helix RAG Retriever` to `Retrieval and Embeddings`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `Store` (e.g. with `main()` and `run_benchmark()`) actually correct?**
  _`Store` has 16 INFERRED edges - model-reasoned connections that need verification._
- **Should `Retrieval and Embeddings` be split into smaller, more focused modules?**
  _Cohesion score 0.05183861082737487 - nodes in this community are weakly interconnected._