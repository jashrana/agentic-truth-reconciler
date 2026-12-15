# Graph Report - agentic-truth-reconciler  (2026-12-16)

## Corpus Check
- 15 files · ~146,687 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1264 nodes · 2973 edges · 58 communities (55 shown, 3 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 342 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Formula and Gold Prep
- Eval Metrics
- LLM Transport Tests
- Models and Baseline
- Source Worker and Validation
- Streamlit UI Tests
- Single-Prompt Baseline
- Dashboard Payload Tests
- Units and Store
- Architecture Write-up
- Results Page Builder
- Dashboard Page Tests
- Results Page Tests
- Pipeline Tests
- Extraction Pipeline
- Divergence Taxonomy
- Design System (DESIGN.md)
- Tech Stack
- README Overview
- Streamlit App
- STAIR Retriever
- Agent Workflow Rules
- Retrieval Metrics
- Agent Workflow Rules
- System Design Diagrams
- Benchmark Runner Tests
- Error Attribution
- E2E Runner
- Retriever Tests
- Dashboard Design Docs
- Retrieval Comparison (ADR 0008)
- Mobile Case View
- Isolation and Grounding
- Gold Review (ADR 0006)
- Benchmark CLI and Replay
- Review Queue Screenshot
- Dashboard Page Builder
- Helix Retrieval
- Domain Glossary
- Plan-Dispatch Design
- Benchmark Test Fakes
- Helix RAG Retriever
- Page Style Tests
- FastAPI App
- Merger and Classifier
- Data Model Diagram
- Case Detail Screenshot
- Overview Tabs Screenshot
- Plotly Charts
- Charts Tests
- Pipeline Flow Diagram
- Retrieval Screenshot
- Results Dashboard Shot
- Overview Panels Shot
- Dashboard Figures Tests
- Report Caveats Tests
- Project Root

## God Nodes (most connected - your core abstractions)
1. `README: Agentic Truth Reconciler` - 40 edges
2. `Store` - 36 edges
3. `Unit` - 35 edges
4. `html()` - 32 edges
5. `start()` - 28 edges
6. `tech-stack.svg diagram` - 25 edges
7. `Case` - 21 edges
8. `CallTelemetry` - 20 edges
9. `create_app()` - 20 edges
10. `result()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `SEC 10-K filing (Source A)` --semantically_similar_to--> `Source A: real SEC 10-K pages`  [INFERRED] [semantically similar]
  docs/img/architecture.svg → README.md
- `Internal ledger (Source B)` --semantically_similar_to--> `Source B: synthetic ledger`  [INFERRED] [semantically similar]
  docs/img/architecture.svg → README.md
- `Orchestrator (pydantic-ai agents)` --semantically_similar_to--> `Orchestrator: plan, read and quote`  [INFERRED] [semantically similar]
  docs/img/system-design.svg → README.md
- `Code decides (plain Python, no AI)` --semantically_similar_to--> `Code decides verdicts`  [INFERRED] [semantically similar]
  docs/img/system-design.svg → README.md
- `A person decides (review queue)` --semantically_similar_to--> `Human review of real disagreements`  [INFERRED] [semantically similar]
  docs/img/architecture.svg → README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Retrieval methods compared on MRR@5/NDCG@5/Recall@5** — docs_img_retrieval_toc_selection, docs_img_retrieval_helixdb_vectors, docs_img_retrieval_helixdb_hybrid, docs_img_retrieval_bm25 [EXTRACTED 1.00]
- **Retrieval methods compared in ADR 0008** — docs_adr_0008_retrieval_comparison_flat_bm25, docs_adr_0008_retrieval_comparison_helixdb_dense, docs_adr_0008_retrieval_comparison_helixdb_hybrid, docs_adr_0008_retrieval_comparison_stair_inspired [EXTRACTED 1.00]
- **System vs baseline comparison charts** — docs_img_pipeline_questions_correct_chart, docs_img_pipeline_planted_error_detection, docs_img_pipeline_false_alarms [EXTRACTED 1.00]
- **Plain-language framing for readers** — docs_img_mobile_case_conflict_terms_glossary, docs_img_mobile_case_conflict_before_the_numbers_caveat, docs_img_overview_recorded_run [INFERRED 0.75]
- **Case detail flow: plan, formula, evidence** — docs_img_case_conflict_plan_lookup, docs_img_case_conflict_formula, docs_img_case_conflict_evidence_section [INFERRED 0.85]
- **Four divergence types and their verdict colours** — context_confirmed_match, context_source_conflict, context_silent_omission, context_schema_drift, design_verdict_colour_rule [INFERRED 0.85]
- **Headline metrics comparing our system with the one-prompt baseline** — docs_img_overview_accuracy_panel, docs_img_overview_planted_errors_caught, docs_img_overview_false_alarms [INFERRED 0.85]
- **Human-in-the-loop resolution of a source conflict** — docs_img_review_queue_source_conflict_badge, docs_img_review_queue_filing_source_a_card, docs_img_review_queue_ledger_source_b_card, docs_img_review_queue_decision_controls [INFERRED 0.85]
- **AI reads, code decides, person settles** — readme_orchestrator, readme_decide, readme_hitl_review, readme_audit_trail [EXTRACTED 1.00]
- **Single HTTP request pipeline (steps 1-8)** — docs_img_request_flow_client, docs_img_request_flow_fastapi, docs_img_request_flow_planner, docs_img_request_flow_two_workers, docs_img_request_flow_classifier, docs_img_request_flow_formula_check, docs_img_request_flow_sqlite, docs_img_request_flow_response [EXTRACTED 1.00]
- **Later human review and recompute (steps 9-11)** — docs_img_request_flow_review_queue, docs_img_request_flow_person_decides, docs_img_request_flow_recompute_and_log [EXTRACTED 1.00]

## Communities (58 total, 3 thin omitted)

### Community 0 - "Formula and Gold Prep"
Cohesion: 0.06
Nodes (47): build(), _case_record(), check_case(), compute(), _gold_row(), key_of(), main(), perturb() (+39 more)

### Community 1 - "Eval Metrics"
Cohesion: 0.06
Nodes (37): _accuracy(), attribute(), _claim_matches(), cost(), _detection(), _fraction(), _gold_value(), grounding() (+29 more)

### Community 2 - "LLM Transport Tests"
Cohesion: 0.09
Nodes (35): agent_transport(), LLM, ReplayMiss, CallTelemetry, call(), clean_env(), fake_time(), FakeTime (+27 more)

### Community 3 - "Models and Baseline"
Cohesion: 0.09
Nodes (13): run_baseline(), run_benchmark(), _stop_if_hopeless(), StopRun, ReconcileRequest, Resolution, Case, Concept (+5 more)

### Community 4 - "Source Worker and Validation"
Cohesion: 0.08
Nodes (24): _by_key(), extract(), _problem(), _prompt(), quote_ok(), value_in_quote(), Claim, ClaimDraft (+16 more)

### Community 5 - "Streamlit UI Tests"
Cohesion: 0.13
Nodes (31): bordered(), captions(), markdown(), queue_css(), queued(), queued_with(), start(), test_a_missing_dashboard_file_is_a_clear_error_and_the_queue_still_works() (+23 more)

### Community 6 - "Single-Prompt Baseline"
Cohesion: 0.12
Nodes (31): BaselineOutput, test_one_call_sees_the_question_and_both_sources(), call(), call(), claim(), dated_report(), gold_case(), omitted() (+23 more)

### Community 7 - "Dashboard Payload Tests"
Cohesion: 0.08
Nodes (21): build_payload(), _case(), _cases(), _claim(), _item(), main(), _replay(), _retrieval() (+13 more)

### Community 8 - "Units and Store"
Cohesion: 0.13
Nodes (21): Unit, _kind(), Store, changed(), row(), run(), test_api_review_flow(), test_conflict_is_provisional_with_one_review() (+13 more)

### Community 9 - "Architecture Write-up"
Cohesion: 0.10
Nodes (37): Architecture write-up (docs/ARCHITECTURE.md), Designed, not built: changes A-D, Case latency p50 6.7 s, p95 65.4 s, Bottleneck: free-tier rate limit, speedup 1.12x, Section 2: Request flow, Section 5: Scalability, Single-machine limits, Section 4: Tech stack (+29 more)

### Community 10 - "Results Page Builder"
Cohesion: 0.12
Nodes (26): _amount(), _badge(), _bar_chart(), build(), conflict_trace(), _css(), _divergence_section(), _e() (+18 more)

### Community 11 - "Dashboard Page Tests"
Cohesion: 0.09
Nodes (20): code(), embedded(), leaves(), logic(), not_recorded(), page_text(), shown(), test_baseline_and_quote_check_are_defined_once_in_the_header() (+12 more)

### Community 12 - "Results Page Tests"
Cohesion: 0.12
Nodes (30): html(), retrieval(), section(), test_bars_are_html_rows_labelled_directly_and_outlined(), test_baseline_and_quote_check_are_defined_once_in_the_terms_line(), test_build_is_deterministic(), test_caught_errors_and_false_alarms_sit_in_one_tile(), test_each_bar_value_sits_inside_its_track_right_after_the_bar() (+22 more)

### Community 13 - "Pipeline Tests"
Cohesion: 0.12
Nodes (23): audit_events(), content(), FakeLLM, inline(), make_case(), margin(), reconcile_client(), sized() (+15 more)

### Community 14 - "Extraction Pipeline"
Cohesion: 0.15
Nodes (22): draft(), extract(), FakeLLM, output(), source(), test_absent_value_needs_no_quote(), test_bad_quote_is_retried_once_for_that_key_then_invalid(), test_claim_that_passes_on_retry() (+14 more)

### Community 15 - "Divergence Taxonomy"
Cohesion: 0.10
Nodes (27): Clean Split, CONFIRMED_MATCH, Filing Excerpt (Source A), Provisional, SCHEMA_DRIFT, SILENT_OMISSION, Source, SOURCE_CONFLICT (+19 more)

### Community 16 - "Design System (DESIGN.md)"
Cohesion: 0.11
Nodes (20): OFL-LICENSE.txt (SIL Open Font License), Baseline, The Audit Ledger (creative north star), Baseline Ochre #c9a227, Charts template, Ink #1b2330, Ochre Text #7a5f00, Omission colour (brown-orange) (+12 more)

### Community 17 - "Tech Stack"
Cohesion: 0.11
Nodes (26): asyncio: 3 model calls at a time, Build and test: uv, pytest, ruff, Playwright, Docker, Classifier: units, 0.5% limit, one verdict a line, FastAPI on uvicorn, Docker image, FinanceBench: 50 questions from Hugging Face, Formula check: safe arithmetic, Google Gemini Flash models, GitHub Pages hosting (+18 more)

### Community 18 - "README Overview"
Cohesion: 0.11
Nodes (26): README: Agentic Truth Reconciler, Agentic Truth Reconciler, Baseline: one prompt to one model, CONFIRMED_MATCH (sources agree), Correct = within 0.5% or printed rounding, Code decides verdicts, Dirty split (evals/dataset/dirty_split.json), Docker image runs the API service (+18 more)

### Community 19 - "Streamlit App"
Cohesion: 0.14
Nodes (12): apply(), badge(), dashboard(), demo_on(), esc(), normalized(), read_page(), recorded() (+4 more)

### Community 20 - "STAIR Retriever"
Cohesion: 0.14
Nodes (14): expand(), _headings(), _item_title(), parse_toc(), retrieve(), Section, _statement_title(), test_a_document_without_headings_is_one_section() (+6 more)

### Community 21 - "Agent Workflow Rules"
Cohesion: 0.13
Nodes (17): Formula, ADR 0007: Concept taxonomy, metrics and package layout, Amendments made while planning, capex and dividends_paid enter Formula as magnitudes, Package layout, Recordings keyed without model ID, --resume mode reuses recordings, 0001 Implementation Plan (+9 more)

### Community 22 - "Retrieval Metrics"
Cohesion: 0.20
Nodes (12): mrr_at_5(), ndcg_at_5(), rank(), recall_at_5(), _scores(), _words(), test_bm25_prefers_the_page_with_the_query_terms(), test_equal_scores_keep_page_order() (+4 more)

### Community 23 - "Agent Workflow Rules"
Cohesion: 0.13
Nodes (12): Definition of Done (ruff + pytest), Live Run, Live Run Limits, Replay, ADR 0005: LLM Provider and Replay, Google Gemini via pydantic-ai, Pacing (3 concurrent, 4.5 s, backoff on 429/503), Models used (+4 more)

### Community 24 - "System Design Diagrams"
Cohesion: 0.15
Nodes (19): Claude outputs/system-design.png (system design render), Section 1: System design (five steps), Benchmark runner (evals/run.py), Code decides (plain Python, no AI), FastAPI service (/reconcile), Gemini Flash models (live mode only), LLM wrapper (llm.py), Orchestrator (pydantic-ai agents) (+11 more)

### Community 25 - "Benchmark Runner Tests"
Cohesion: 0.18
Nodes (10): bench(), cases(), events(), FailingLLM, fake_run(), test_a_stopped_run_keeps_the_old_database(), test_full_runs_start_with_a_clean_database(), test_hopeless_errors_stop_the_run() (+2 more)

### Community 26 - "Error Attribution"
Cohesion: 0.15
Nodes (15): Error Attribution, EXTRACTION_ERROR, FORMULA_ERROR, RECONCILIATION_ERROR, Unverified colour (gray), End-to-end accuracy metric, Extraction accuracy metric, Evaluation metrics (+7 more)

### Community 27 - "E2E Runner"
Cohesion: 0.21
Nodes (6): listener(), main(), run_checks(), stop(), wait_until_healthy(), test_the_app_imports_when_streamlit_runs_it_with_only_ui_on_the_path()

### Community 28 - "Retriever Tests"
Cohesion: 0.14
Nodes (4): embedders(), Embedders, retriever(), vector()

### Community 29 - "Dashboard Design Docs"
Cohesion: 0.17
Nodes (15): Streamlit tabs navigation, Two surfaces: Streamlit dashboard and static results page, Performance: p50/p95 latency, speedup, tokens, cost, dashboard.html (static results dashboard), Replay a case view, Tabbed dashboard layout, index.html (static results page), Estimated cost of the whole run (+7 more)

### Community 30 - "Retrieval Comparison (ADR 0008)"
Cohesion: 0.18
Nodes (15): ADR 0008: Compare flat, vector and structure-aware retrieval, fastembed local embeddings, Flat BM25 retrieval, Rule-based heading extraction, HelixDB dense retrieval (bge-small-en-v1.5), HelixDB embedded in-memory, HelixDB hybrid retrieval (RRF k=60), MRR@5, NDCG@5, Recall@5 metrics (+7 more)

### Community 31 - "Mobile Case View"
Cohesion: 0.13
Nodes (13): case-conflict.png (results dashboard, Cases tab, SOURCE_CONFLICT case), Terms glossary (case, our system, one-prompt baseline, quote check), Dashboard / Review queue tabs, Mobile screenshot: results dashboard Cases view (conflict case), Before the numbers caveat (synthetic ledger, mixed models), Synthetic ledger second source with planted errors, Terms glossary (case, system, baseline, quote check), Results dashboard overview screenshot (+5 more)

### Community 32 - "Isolation and Grounding"
Cohesion: 0.16
Nodes (12): Citation Grounding Rate, Claim, Dirty Split, Reconciled Value, Worker, ADR 0002: Scope and Deterministic Computation, Evaluation Design (25 clean, 25 dirty, 9/8/8), ADR 0003: Plan Then Dispatch Schema (+4 more)

### Community 33 - "Gold Review (ADR 0006)"
Cohesion: 0.23
Nodes (11): Gold Label, Self-Check, ADR 0001: Source B is a controlled synthetic ledger, Anti-leakage rules, evals/dataset/gold_labels.json, Silent perturbation rules per divergence type, Decision: Source B is a synthetic ledger, ADR 0006: Gold Dataset Authoring (+3 more)

### Community 34 - "Benchmark CLI and Replay"
Cohesion: 0.20
Nodes (7): replay_result(), benchmark(), gold_pages(), main(), main(), load_models(), test_load_models_defaults_and_environment()

### Community 35 - "Review Queue Screenshot"
Cohesion: 0.18
Nodes (13): Review Queue screenshot (human review of a source conflict), Decision controls: Approve A, Approve B, Custom value + Unit, Override, Replayed demo example notice (changes reset on restart), Verbatim evidence quote code blocks, Filing (Source A) card: 65,398 USD millions, Page 66, Ledger (Source B) card: 62,789 USD millions, page not recorded, Provisional answer uses filing value 65,398,000,000, Provisional (waiting for a person) badge (+5 more)

### Community 36 - "Dashboard Page Builder"
Cohesion: 0.22
Nodes (6): build(), _json(), main(), pages_of(), _write(), test_build_is_deterministic()

### Community 37 - "Helix Retrieval"
Cohesion: 0.15
Nodes (3): chunks(), fastembed_embedders(), rrf()

### Community 38 - "Domain Glossary"
Cohesion: 0.21
Nodes (12): Case, Concept, HITL Review Item, HITL Routing Precision, Line Item, Line-Item Key, Perturbation, Plan (+4 more)

### Community 39 - "Plan-Dispatch Design"
Cohesion: 0.21
Nodes (13): Planner, Model Defaults (gemini-3.8-flash planner, gemini-3.5-flash-lite worker), Plan architecture: Planner, isolated Workers, pure-Python merge, Models Used (mixed planner/baseline models), requirements.txt (uv-exported pinned dependencies), datasets 5.2.0, fastapi 0.168.0, google-genai 3.9.0 (+5 more)

### Community 40 - "Benchmark Test Fakes"
Cohesion: 0.18
Nodes (7): bench(), case(), FakeRAG, SectionLLM, test_four_methods_side_by_side(), test_unrecorded_section_choices_leave_that_method_blank(), test_unusable_section_choice_scores_zero()

### Community 42 - "Page Style Tests"
Cohesion: 0.23
Nodes (11): style(), test_a_badge_is_the_plain_label_with_the_code_name_small_in_mono(), test_a_missed_case_has_no_rank_to_show(), test_the_design_rules_hold_in_the_stylesheet(), test_the_four_overview_tiles_are_two_by_two_and_stack_on_a_phone(), test_badges_use_only_the_embedded_mono_weight(), test_no_old_jargon_is_left_in_the_page_text(), test_tables_are_capped_on_a_wide_screen() (+3 more)

### Community 43 - "FastAPI App"
Cohesion: 0.22
Nodes (4): _benchmark_cases(), create_app(), reconcile(), test_api_rejects_bad_resolutions()

### Community 44 - "Merger and Classifier"
Cohesion: 0.22
Nodes (6): solve(), from_base(), to_base(), test_solve_keeps_sign_of_other_concepts(), test_solve_uses_outflow_magnitude_and_rescales(), test_unit_conversion()

### Community 45 - "Data Model Diagram"
Cohesion: 0.42
Nodes (9): Section 3: Data model (results, reviews, audit), audit table (id, at, run_id, event, payload), Claim, ItemResult, data-model.png (rendered diagram), ReconciliationResult, results table (run_id PK, case_id, payload JSON), reviews table (review queue) (+1 more)

### Community 46 - "Case Detail Screenshot"
Cohesion: 0.22
Nodes (9): Before the numbers caveat (synthetic ledger second source), Case detail: financebench_id_04412 (Lockheed Martin FY2020 asset turnover), Evidence section with per-metric rows, Formula: revenue / average total assets, Plan: what our system decided to look up (revenue_FY2020, total_assets_FY2020, total_assets_FY2019), Planted-error case with model labels (gemini-3.5-flash-lite for system and baseline), Provisional value (Filing, Source A): 65,398 USD millions, Real disagreement SOURCE_CONFLICT badge (red) on revenue_FY2020 (+1 more)

### Community 47 - "Overview Tabs Screenshot"
Cohesion: 0.22
Nodes (8): Section tabs: Overview, Our system vs one prompt, Cases, Retrieval, Limits, False alarms on cases without planted error (8.0% vs 12.0%), Model group and Show filters, One-prompt baseline, Planted-error detection (100.0% vs 88.0% caught), Questions answered correctly (88.0% vs 72.0%), Synthetic ledger second source (lines changed on purpose), Our system vs one prompt comparison

### Community 48 - "Plotly Charts"
Cohesion: 0.39
Nodes (6): attribution(), f1_by_type(), _figure(), pipeline_vs_baseline(), retrieval(), _share()

### Community 49 - "Charts Tests"
Cohesion: 0.28
Nodes (3): test_accuracy_figure_is_percent_of_cases_for_both_systems(), test_retrieval_figure_has_one_bar_group_per_method(), values()

### Community 50 - "Pipeline Flow Diagram"
Cohesion: 0.46
Nodes (8): AI reads both (planner and workers), Code decides: one verdict per line, Final answer recomputed and saved in audit trail, Internal ledger (Source B), A person decides (review queue), architecture.png (rendered diagram), SEC 10-K filing (Source A), architecture.svg diagram

### Community 51 - "Retrieval Screenshot"
Cohesion: 0.36
Nodes (6): Keyword search (BM25): MRR@5 0.051, NDCG@5 0.058, Recall@5 0.100, Keyword and meaning search (HelixDB hybrid): MRR@5 0.337, NDCG@5 0.329, Recall@5 0.410, Meaning-based search (HelixDB vectors): MRR@5 0.577, NDCG@5 0.589, Recall@5 0.720, Retrieval metrics MRR@5, NDCG@5, Recall@5 with bar chart, Retrieval section: ranks every filing page by likelihood of holding the answer, Table-of-contents selection (STAIR-inspired): MRR@5 0.980, NDCG@5 0.961, Recall@5 0.960

### Community 52 - "Results Dashboard Shot"
Cohesion: 0.29
Nodes (5): Static results page link, Recorded run of 50 FinanceBench questions (offline replay), Toggle: All 50 questions vs Same-model 40 questions, Retrieval tab screenshot of results dashboard, Agentic Truth Reconciler results dashboard (tabs: Overview, Our system vs one prompt, Cases, Retrieval, Limits)

### Community 53 - "Overview Panels Shot"
Cohesion: 0.43
Nodes (5): Questions answered correctly panel (88.0% vs 72.0%), False alarms (8.0% vs 12.0%, fewer is better), One-prompt baseline (same model, single prompt), Our system (two-source checking engine), Planted errors caught (100.0% vs 88.0%)

### Community 54 - "Dashboard Figures Tests"
Cohesion: 0.38
Nodes (6): figures(), only_one_model(), test_cost_is_two_labelled_figures_and_says_retrieval_is_unpriced(), test_the_accuracy_tile_gives_both_comparisons_at_equal_weight(), test_the_accuracy_tile_has_one_figure_for_a_single_model_run(), tile_of()

### Community 55 - "Report Caveats Tests"
Cohesion: 0.50
Nodes (3): caveats(), test_every_caveat_in_the_report_is_covered_by_the_page(), test_report_and_page_agree_on_the_unscorable_cases()

## Knowledge Gaps
- **64 isolated node(s):** `agentic-truth-reconciler`, `ADR 0006: Gold Dataset Authoring`, `Definition of Done (ruff + pytest)`, `Google Gemini via pydantic-ai`, `Primary user: portfolio viewer` (+59 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 298 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PatronusAI/financebench dataset` connect `Tech Stack` to `README Overview`, `Dashboard Design Docs`, `Plan-Dispatch Design`?**
  _High betweenness centrality (0.176) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Store` (e.g. with `main()` and `run_benchmark()`) actually correct?**
  _`Store` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `agentic-truth-reconciler`, `ADR 0006: Gold Dataset Authoring`, `Definition of Done (ruff + pytest)` to the rest of the system?**
  _64 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Formula and Gold Prep` be split into smaller, more focused modules?**
  _Cohesion score 0.05673274094326726 - nodes in this community are weakly interconnected._
- **Why does `README: Agentic Truth Reconciler` connect `README Overview` to `Architecture Write-up`, `Data Model Diagram`, `Tech Stack`, `Pipeline Flow Diagram`, `System Design Diagrams`?**
  _High betweenness centrality (0.168) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `Unit` (e.g. with `_gold_value()` and `compute()`) actually correct?**
  _`Unit` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Should `Eval Metrics` be split into smaller, more focused modules?**
  _Cohesion score 0.06174863387978142 - nodes in this community are weakly interconnected._