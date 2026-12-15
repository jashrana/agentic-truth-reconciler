# Graph Report - agentic-truth-reconciler  (2026-12-16)

## Corpus Check
- 66 files · ~139,933 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1178 nodes · 2842 edges · 56 communities (51 shown, 5 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 337 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Formula and Gold Prep
- Single-Prompt Baseline
- Streamlit UI Tests
- Eval Metrics
- LLM Transport Tests
- Results Page Tests
- Units and Store
- Results Page Builder
- Dashboard Page Tests
- Agent Workflow Rules
- Benchmark CLI and Replay
- Retrieval Metrics
- Pipeline Tests
- Extraction Pipeline
- Divergence Taxonomy
- FastAPI App
- Dashboard Design Docs
- Design System (DESIGN.md)
- Merger and Classifier
- STAIR Retriever
- Domain Glossary
- Streamlit App
- Sources and Splits
- Architecture Diagram
- Source Worker
- Dashboard Payload Tests
- Benchmark Runner Tests
- Planner
- E2E Runner
- Retriever Tests
- Mobile Case View
- Helix RAG Retriever
- Plan-Dispatch Design
- Retrieval Comparison (ADR 0008)
- Dashboard Payload
- Review Queue Screenshot
- Gold Review (ADR 0006)
- Classifier Tests
- Dispatcher
- Page Style Tests
- Case Detail Screenshot
- Overview Tabs Screenshot
- Dashboard Page Builder
- Run Control
- Plotly Charts
- Charts Tests
- LLM Client
- Retrieval Screenshot
- Helix Retrieval
- Gold Data Tests
- Results Dashboard Shot
- Overview Panels Shot
- Dashboard Figures Tests
- Project Root

## God Nodes (most connected - your core abstractions)
1. `Store` - 36 edges
2. `Unit` - 35 edges
3. `html()` - 32 edges
4. `start()` - 28 edges
5. `Case` - 21 edges
6. `create_app()` - 20 edges
7. `CallTelemetry` - 20 edges
8. `result()` - 20 edges
9. `run()` - 20 edges
10. `DivergenceType` - 19 edges

## Surprising Connections (you probably didn't know these)
- `Positioning: code decides, model proposes` --semantically_similar_to--> `The AI reads. Code decides. A person settles real conflicts.`  [INFERRED] [semantically similar]
  PRODUCT.md → docs/img/architecture.svg
- `Final answer (recomputed and saved in SQLite audit trail)` --references--> `data/reconciler.db (review queue)`  [INFERRED]
  docs/img/architecture.png → PRODUCT.md
- `Input: SEC 10-K filing (Source A, real, public)` --references--> `Filing Excerpt (Source A)`  [INFERRED]
  docs/img/architecture.svg → CONTEXT.md
- `Input: Internal ledger (Source B, synthetic)` --references--> `Synthetic Ledger (Source B)`  [INFERRED]
  docs/img/architecture.svg → CONTEXT.md
- `AI stage: planner and workers read both and quote` --references--> `Planner`  [INFERRED]
  docs/img/architecture.svg → CONTEXT.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Plan, Extract, Classify, Resolve pipeline** — context_planner, context_worker, src_agentic_truth_reconciler_agents_classifier, context_hitl_review_item [INFERRED 0.85]
- **Four divergence types and their verdict colours** — context_confirmed_match, context_source_conflict, context_silent_omission, context_schema_drift, design_verdict_colour_rule [INFERRED 0.85]
- **Retrieval methods compared in ADR 0008** — docs_adr_0008_retrieval_comparison_flat_bm25, docs_adr_0008_retrieval_comparison_helixdb_dense, docs_adr_0008_retrieval_comparison_helixdb_hybrid, docs_adr_0008_retrieval_comparison_stair_inspired [EXTRACTED 1.00]
- **Read, decide, review, finalize pipeline** — docs_img_architecture_ai_reads_both, docs_img_architecture_code_decides, docs_img_architecture_person_decides, docs_img_architecture_final_answer [EXTRACTED 1.00]
- **Per-line verdict categories** — docs_img_architecture_sources_agree, docs_img_architecture_real_disagreement, docs_img_architecture_missing_from_ledger, docs_img_architecture_same_fact_new_label [EXTRACTED 1.00]
- **Case detail flow: plan, formula, evidence** — docs_img_case_conflict_plan_lookup, docs_img_case_conflict_formula, docs_img_case_conflict_evidence_section [INFERRED 0.85]
- **Plain-language framing for readers** — docs_img_mobile_case_conflict_terms_glossary, docs_img_mobile_case_conflict_before_the_numbers_caveat, docs_img_overview_recorded_run [INFERRED 0.75]
- **Headline metrics comparing our system with the one-prompt baseline** — docs_img_overview_accuracy_panel, docs_img_overview_planted_errors_caught, docs_img_overview_false_alarms [INFERRED 0.85]
- **System vs baseline comparison charts** — docs_img_pipeline_questions_correct_chart, docs_img_pipeline_planted_error_detection, docs_img_pipeline_false_alarms [EXTRACTED 1.00]
- **Retrieval methods compared on MRR@5/NDCG@5/Recall@5** — docs_img_retrieval_toc_selection, docs_img_retrieval_helixdb_vectors, docs_img_retrieval_helixdb_hybrid, docs_img_retrieval_bm25 [EXTRACTED 1.00]
- **Human-in-the-loop resolution of a source conflict** — docs_img_review_queue_source_conflict_badge, docs_img_review_queue_filing_source_a_card, docs_img_review_queue_ledger_source_b_card, docs_img_review_queue_decision_controls [INFERRED 0.85]

## Communities (56 total, 5 thin omitted)

### Community 0 - "Formula and Gold Prep"
Cohesion: 0.06
Nodes (42): Formula, capex and dividends_paid enter Formula as magnitudes, build(), _case_record(), check_case(), compute(), _gold_row(), key_of() (+34 more)

### Community 1 - "Single-Prompt Baseline"
Cohesion: 0.10
Nodes (32): BaselineOutput, run_baseline(), test_one_call_sees_the_question_and_both_sources(), call(), call(), claim(), dated_report(), gold_case() (+24 more)

### Community 2 - "Streamlit UI Tests"
Cohesion: 0.11
Nodes (35): changed(), row(), bordered(), captions(), markdown(), queue_css(), queued(), queued_with() (+27 more)

### Community 3 - "Eval Metrics"
Cohesion: 0.09
Nodes (26): _accuracy(), attribute(), _claim_matches(), cost(), _detection(), _fraction(), _gold_value(), grounding() (+18 more)

### Community 4 - "LLM Transport Tests"
Cohesion: 0.13
Nodes (33): agent_transport(), call(), clean_env(), fake_time(), FakeTime, http(), make(), ok() (+25 more)

### Community 5 - "Results Page Tests"
Cohesion: 0.11
Nodes (33): caveats(), html(), retrieval(), section(), test_bars_are_html_rows_labelled_directly_and_outlined(), test_baseline_and_quote_check_are_defined_once_in_the_terms_line(), test_build_is_deterministic(), test_caught_errors_and_false_alarms_sit_in_one_tile() (+25 more)

### Community 6 - "Units and Store"
Cohesion: 0.14
Nodes (18): Unit, _kind(), Store, run(), test_api_review_flow(), test_conflict_is_provisional_with_one_review(), test_omission_and_drift_need_no_review(), test_primary_without_value_has_no_answer_until_resolved() (+10 more)

### Community 7 - "Results Page Builder"
Cohesion: 0.12
Nodes (26): _amount(), _badge(), _bar_chart(), build(), conflict_trace(), _css(), _divergence_section(), _e() (+18 more)

### Community 8 - "Dashboard Page Tests"
Cohesion: 0.08
Nodes (21): code(), embedded(), leaves(), logic(), not_recorded(), page_text(), shown(), test_a_missed_case_has_no_rank_to_show() (+13 more)

### Community 9 - "Agent Workflow Rules"
Cohesion: 0.08
Nodes (27): Definition of Done (ruff + pytest), Live Run, Live Run Limits, Replay, ADR 0005: LLM Provider and Replay, Google Gemini via pydantic-ai, Pacing (3 concurrent, 4.5 s, backoff on 429/503), Amendments made while planning (+19 more)

### Community 10 - "Benchmark CLI and Replay"
Cohesion: 0.13
Nodes (11): main(), replay_result(), benchmark(), gold_pages(), main(), pages_of(), _write(), main() (+3 more)

### Community 11 - "Retrieval Metrics"
Cohesion: 0.11
Nodes (20): mrr_at_5(), ndcg_at_5(), rank(), recall_at_5(), _scores(), _words(), bench(), case() (+12 more)

### Community 12 - "Pipeline Tests"
Cohesion: 0.12
Nodes (25): audit_events(), content(), FakeLLM, inline(), make_case(), margin(), reconcile_client(), sized() (+17 more)

### Community 13 - "Extraction Pipeline"
Cohesion: 0.15
Nodes (22): draft(), extract(), FakeLLM, output(), source(), test_absent_value_needs_no_quote(), test_bad_quote_is_retried_once_for_that_key_then_invalid(), test_claim_that_passes_on_retry() (+14 more)

### Community 14 - "Divergence Taxonomy"
Cohesion: 0.10
Nodes (28): CONFIRMED_MATCH, HITL Review Item, HITL Routing Precision, Perturbation, Provisional, SCHEMA_DRIFT, SILENT_OMISSION, SOURCE_CONFLICT (+20 more)

### Community 15 - "FastAPI App"
Cohesion: 0.12
Nodes (10): _benchmark_cases(), create_app(), reconcile(), ReconcileRequest, Resolution, Case, HITLReviewItem, ReconciliationResult (+2 more)

### Community 16 - "Dashboard Design Docs"
Cohesion: 0.09
Nodes (28): Streamlit tabs navigation, Two surfaces: Streamlit dashboard and static results page, End-to-end accuracy metric, Performance: p50/p95 latency, speedup, tokens, cost, dashboard.html (static results dashboard), Replay a case view, Tabbed dashboard layout, index.html (static results page) (+20 more)

### Community 17 - "Design System (DESIGN.md)"
Cohesion: 0.10
Nodes (22): OFL-LICENSE.txt (SIL Open Font License), Baseline, The Audit Ledger (creative north star), Baseline Ochre #c9a227, Charts template, Ink #1b2330, Ochre Text #7a5f00, Pipeline Steel #2a6f97 (+14 more)

### Community 18 - "Merger and Classifier"
Cohesion: 0.14
Nodes (12): Package layout, Task 3: Merger and classifier, classify(), _close(), _differ(), normalize_period(), reconcile(), DivergenceType (+4 more)

### Community 19 - "STAIR Retriever"
Cohesion: 0.13
Nodes (14): expand(), _headings(), _item_title(), parse_toc(), retrieve(), Section, _statement_title(), test_a_document_without_headings_is_one_section() (+6 more)

### Community 20 - "Domain Glossary"
Cohesion: 0.12
Nodes (23): Case, Citation Grounding Rate, Claim, Concept, Error Attribution, EXTRACTION_ERROR, FORMULA_ERROR, Line Item (+15 more)

### Community 21 - "Streamlit App"
Cohesion: 0.17
Nodes (11): apply(), badge(), dashboard(), demo_on(), esc(), normalized(), read_page(), recorded() (+3 more)

### Community 22 - "Sources and Splits"
Cohesion: 0.15
Nodes (16): Clean Split, Dirty Split, Filing Excerpt (Source A), Source, Synthetic Ledger (Source B), ADR 0001: Source B is a controlled synthetic ledger, Anti-leakage rules, evals/dataset/gold_labels.json (+8 more)

### Community 23 - "Architecture Diagram"
Cohesion: 0.15
Nodes (20): architecture.svg (How Agentic Truth Reconciler works), AI reads both (planner and workers; quotes each number verbatim with page), AI stage: planner and workers read both and quote, Code decides (one verdict per line), Code decides: one verdict per line, tolerance 0.5%, Input: SEC 10-K filing (Source A, real, public), Final answer (recomputed and saved in SQLite audit trail), Internal ledger (Source B, synthetic) (+12 more)

### Community 24 - "Source Worker"
Cohesion: 0.19
Nodes (11): _by_key(), extract(), _problem(), _prompt(), quote_ok(), value_in_quote(), Claim, ClaimDraft (+3 more)

### Community 25 - "Dashboard Payload Tests"
Cohesion: 0.13
Nodes (9): to_json(), by_case(), payload(), test_a_conflict_keeps_both_sources_values_pages_and_quotes(), test_building_twice_gives_the_same_bytes(), test_case_counts_match_the_report(), test_every_caveat_id_is_present_once_and_the_text_is_not_copied_elsewhere(), test_the_committed_json_is_a_fresh_build() (+1 more)

### Community 26 - "Benchmark Runner Tests"
Cohesion: 0.18
Nodes (10): bench(), cases(), events(), FailingLLM, fake_run(), test_a_stopped_run_keeps_the_old_database(), test_full_runs_start_with_a_clean_database(), test_hopeless_errors_stop_the_run() (+2 more)

### Community 27 - "Planner"
Cohesion: 0.18
Nodes (11): Concept, Plan, plan(), test_a_claim_value_with_a_huge_exponent_is_refused(), test_a_formula_of_a_thousand_characters_is_not_a_plan(), test_claim_requires_source_and_defaults_to_valid(), test_concept_list_is_closed(), test_ids_that_name_files_cannot_hold_path_characters() (+3 more)

### Community 28 - "E2E Runner"
Cohesion: 0.21
Nodes (6): listener(), main(), run_checks(), stop(), wait_until_healthy(), test_the_app_imports_when_streamlit_runs_it_with_only_ui_on_the_path()

### Community 29 - "Retriever Tests"
Cohesion: 0.14
Nodes (4): embedders(), Embedders, retriever(), vector()

### Community 30 - "Mobile Case View"
Cohesion: 0.13
Nodes (13): case-conflict.png (results dashboard, Cases tab, SOURCE_CONFLICT case), Terms glossary (case, our system, one-prompt baseline, quote check), Dashboard / Review queue tabs, Mobile screenshot: results dashboard Cases view (conflict case), Before the numbers caveat (synthetic ledger, mixed models), Synthetic ledger second source with planted errors, Terms glossary (case, system, baseline, quote check), Results dashboard overview screenshot (+5 more)

### Community 31 - "Helix RAG Retriever"
Cohesion: 0.20
Nodes (3): chunks(), HelixRAGRetriever, rrf()

### Community 32 - "Plan-Dispatch Design"
Cohesion: 0.18
Nodes (13): Planner, Worker, Model Defaults (gemini-3.8-flash planner, gemini-3.5-flash-lite worker), Plan architecture: Planner, isolated Workers, pure-Python merge, Models Used (mixed planner/baseline models), Docker image runs the API service, requirements.txt (uv-exported pinned dependencies), fastapi 0.168.0 (+5 more)

### Community 33 - "Retrieval Comparison (ADR 0008)"
Cohesion: 0.20
Nodes (14): ADR 0008: Compare flat, vector and structure-aware retrieval, fastembed local embeddings, Flat BM25 retrieval, Rule-based heading extraction, HelixDB dense retrieval (bge-small-en-v1.5), HelixDB embedded in-memory, HelixDB hybrid retrieval (RRF k=60), MRR@5, NDCG@5, Recall@5 metrics (+6 more)

### Community 34 - "Dashboard Payload"
Cohesion: 0.22
Nodes (9): build_payload(), _case(), _cases(), _claim(), _item(), _replay(), _retrieval(), _summary() (+1 more)

### Community 35 - "Review Queue Screenshot"
Cohesion: 0.18
Nodes (13): Review Queue screenshot (human review of a source conflict), Decision controls: Approve A, Approve B, Custom value + Unit, Override, Replayed demo example notice (changes reset on restart), Verbatim evidence quote code blocks, Filing (Source A) card: 65,398 USD millions, Page 66, Ledger (Source B) card: 62,789 USD millions, page not recorded, Provisional answer uses filing value 65,398,000,000, Provisional (waiting for a person) badge (+5 more)

### Community 36 - "Gold Review (ADR 0006)"
Cohesion: 0.23
Nodes (11): Gold Label, Self-Check, ADR 0006: Gold Dataset Authoring, Gold Data Review, Per-case gold entries (question, formula, split, ledger rows), Self-Check failures (id_04980, id_05718), Benchmark Report, Cases with an Error (+3 more)

### Community 37 - "Classifier Tests"
Cohesion: 0.27
Nodes (10): normalize_label(), absent(), claim(), merged(), test_classify(), test_normalize_label(), test_normalize_period(), test_reconcile_has_no_value_without_source_a() (+2 more)

### Community 38 - "Dispatcher"
Cohesion: 0.24
Nodes (4): LineItemSpec, dispatch(), run(), test_key_is_concept_and_period()

### Community 39 - "Page Style Tests"
Cohesion: 0.29
Nodes (9): style(), test_a_badge_is_the_plain_label_with_the_code_name_small_in_mono(), test_the_design_rules_hold_in_the_stylesheet(), test_the_four_overview_tiles_are_two_by_two_and_stack_on_a_phone(), test_badges_use_only_the_embedded_mono_weight(), test_no_old_jargon_is_left_in_the_page_text(), test_tables_are_capped_on_a_wide_screen(), test_the_flat_tiles_have_no_fill_shadow_or_box() (+1 more)

### Community 40 - "Case Detail Screenshot"
Cohesion: 0.22
Nodes (9): Before the numbers caveat (synthetic ledger second source), Case detail: financebench_id_04412 (Lockheed Martin FY2020 asset turnover), Evidence section with per-metric rows, Formula: revenue / average total assets, Plan: what our system decided to look up (revenue_FY2020, total_assets_FY2020, total_assets_FY2019), Planted-error case with model labels (gemini-3.5-flash-lite for system and baseline), Provisional value (Filing, Source A): 65,398 USD millions, Real disagreement SOURCE_CONFLICT badge (red) on revenue_FY2020 (+1 more)

### Community 41 - "Overview Tabs Screenshot"
Cohesion: 0.22
Nodes (8): Section tabs: Overview, Our system vs one prompt, Cases, Retrieval, Limits, False alarms on cases without planted error (8.0% vs 12.0%), Model group and Show filters, One-prompt baseline, Planted-error detection (100.0% vs 88.0% caught), Questions answered correctly (88.0% vs 72.0%), Synthetic ledger second source (lines changed on purpose), Our system vs one prompt comparison

### Community 42 - "Dashboard Page Builder"
Cohesion: 0.28
Nodes (4): build(), _json(), main(), test_build_is_deterministic()

### Community 43 - "Run Control"
Cohesion: 0.25
Nodes (4): run_benchmark(), _stop_if_hopeless(), StopRun, ReplayMiss

### Community 44 - "Plotly Charts"
Cohesion: 0.39
Nodes (6): attribution(), f1_by_type(), _figure(), pipeline_vs_baseline(), retrieval(), _share()

### Community 45 - "Charts Tests"
Cohesion: 0.28
Nodes (3): test_accuracy_figure_is_percent_of_cases_for_both_systems(), test_retrieval_figure_has_one_bar_group_per_method(), values()

### Community 47 - "Retrieval Screenshot"
Cohesion: 0.36
Nodes (6): Keyword search (BM25): MRR@5 0.051, NDCG@5 0.058, Recall@5 0.100, Keyword and meaning search (HelixDB hybrid): MRR@5 0.337, NDCG@5 0.329, Recall@5 0.410, Meaning-based search (HelixDB vectors): MRR@5 0.577, NDCG@5 0.589, Recall@5 0.720, Retrieval metrics MRR@5, NDCG@5, Recall@5 with bar chart, Retrieval section: ranks every filing page by likelihood of holding the answer, Table-of-contents selection (STAIR-inspired): MRR@5 0.980, NDCG@5 0.961, Recall@5 0.960

### Community 49 - "Gold Data Tests"
Cohesion: 0.43
Nodes (4): claim(), load(), test_committed_split_shape(), test_rules_reproduce_every_gold_label()

### Community 50 - "Results Dashboard Shot"
Cohesion: 0.29
Nodes (5): Static results page link, Recorded run of 50 FinanceBench questions (offline replay), Toggle: All 50 questions vs Same-model 40 questions, Retrieval tab screenshot of results dashboard, Agentic Truth Reconciler results dashboard (tabs: Overview, Our system vs one prompt, Cases, Retrieval, Limits)

### Community 51 - "Overview Panels Shot"
Cohesion: 0.43
Nodes (5): Questions answered correctly panel (88.0% vs 72.0%), False alarms (8.0% vs 12.0%, fewer is better), One-prompt baseline (same model, single prompt), Our system (two-source checking engine), Planted errors caught (100.0% vs 88.0%)

### Community 52 - "Dashboard Figures Tests"
Cohesion: 0.38
Nodes (6): figures(), only_one_model(), test_cost_is_two_labelled_figures_and_says_retrieval_is_unpriced(), test_the_accuracy_tile_gives_both_comparisons_at_equal_weight(), test_the_accuracy_tile_has_one_figure_for_a_single_model_run(), tile_of()

## Knowledge Gaps
- **43 isolated node(s):** `Google Gemini via pydantic-ai`, `ADR 0006: Gold Dataset Authoring`, `Definition of Done (ruff + pytest)`, `agentic-truth-reconciler`, `Case` (+38 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 278 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HITL Review Item` connect `Divergence Taxonomy` to `Design System (DESIGN.md)`, `Merger and Classifier`, `Domain Glossary`, `Architecture Diagram`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `Store` (e.g. with `main()` and `run_benchmark()`) actually correct?**
  _`Store` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Google Gemini via pydantic-ai`, `ADR 0006: Gold Dataset Authoring`, `Definition of Done (ruff + pytest)` to the rest of the system?**
  _43 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Formula and Gold Prep` be split into smaller, more focused modules?**
  _Cohesion score 0.0636523266022827 - nodes in this community are weakly interconnected._
- **Why does `Claim` connect `Domain Glossary` to `Plan-Dispatch Design`, `Design System (DESIGN.md)`, `Merger and Classifier`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `Unit` (e.g. with `_gold_value()` and `compute()`) actually correct?**
  _`Unit` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Should `Single-Prompt Baseline` be split into smaller, more focused modules?**
  _Cohesion score 0.10202020202020202 - nodes in this community are weakly interconnected._