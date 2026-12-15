# Agentic Truth Reconciler

**A multi-agent system that checks an SEC 10-K filing against a second record. The AI reads and quotes. Plain code decides. A person settles the real conflicts.**

[![CI](https://github.com/jashrana/agentic-truth-reconciler/actions/workflows/ci.yml/badge.svg)](https://github.com/jashrana/agentic-truth-reconciler/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-2a6f97?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-service-2a6f97?style=flat-square)
![pydantic-ai](https://img.shields.io/badge/pydantic--ai-agents-2a6f97?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-audit%20trail-2a6f97?style=flat-square)
![Streamlit](https://img.shields.io/badge/Streamlit-review%20queue-2a6f97?style=flat-square)
![Licence MIT](https://img.shields.io/badge/Licence-MIT-1b2330?style=flat-square)

## Start here

- **[Live demo: interactive dashboard and review queue](https://agentic-truth-reconciler.streamlit.app/)**. It may take a moment to wake. The demo replays recorded runs and makes no live model calls.
- **[Results page](https://jashrana.github.io/agentic-truth-reconciler/)**: every benchmark figure, each beside its caveat.
- **[Architecture and diagrams](docs/ARCHITECTURE.md)**: system design, request flow, data model, tech stack and scalability.
- **[Full evaluation report](evals/reports/report.md)**: every figure with its caveats.
- **[Walkthrough notebook](notebooks/architecture_and_eval_walkthrough.ipynb)**: the architecture and the evaluation, step by step.

**Contents:** [The problem](#the-problem) · [Results](#results) · [What it was tested against](#what-it-was-tested-against) · [How it works](#how-it-works) · [Diagrams](#diagrams) · [For engineers](#for-engineers) · [Limits](#limits) · [Run it](#run-it) · [Repository layout](#repository-layout) · [Data and licence](#data-and-licence)

## The problem

Two records of the same company should agree, and often they don't. For example, the filing says Lockheed Martin's FY2020 net sales were $65,398M. The second record says $62,789M, an error we planted in a synthetic ledger.

- The tool flags the 4% gap.
- It shows both verbatim quotes, with the filing's page number.
- It asks a person which one is right, and logs the decision.

## Results

| | Our system | One prompt to one model (baseline) |
|---|---|---|
| Questions answered correctly, all 50 | **44 of 50** | 36 of 50 |
| Same 40 questions that ran on a single model | **35 of 40** | 27 of 40 |
| Planted errors caught, out of 25 | **25 of 25** | 22 of 25 |
| Clean cases wrongly flagged, out of 25 (fewer is better) | **2 of 25** | 3 of 25 |
| Cost of the run at list price. Leaves out the 50 table-of-contents retrieval calls, made in a separate test of finding the right page | $0.17 | **$0.09** |

The **baseline** is the same model given the filing pages, the ledger and the question in a single prompt. The system is more accurate and costs about twice as much. Read the numbers with the [limits](#limits) below: the second source is a synthetic ledger we built, we planted the errors ourselves, and there are only 8-9 cases per error type.

## What it was tested against

- **Questions:** 50 questions about company filings from FinanceBench, a public test set, covering 44 filings.
- **Source A:** the real SEC 10-K. The system is given the pages that hold the answer, not the whole report, and so is the baseline.
- **Source B:** a synthetic ledger, meaning a stand-in for a company's internal books that we built ourselves.
- **Cases:** each question is one case. In 25 we planted an error in the ledger. The other 25 are clean.
- **Correct** means the answer is within 0.5% of the reference answer, or within its printed rounding.

## How it works

![Architecture: a filing and a ledger go to an AI that reads and quotes each number; code gives every line one verdict; only real disagreements go to a person; the answer is recomputed and saved to an audit trail.](docs/img/architecture.png)

Steps are numbered as in the [system design diagram](docs/img/system-design.png).

1. **Ask.** The API (the service other programs send requests to) takes the question.
2. **Plan, read and quote.** The orchestrator (the code that coordinates the work) has the AI list the numbers it needs and the formula that combines them. Then, for each source, the AI copies out every number with a word-for-word quote and, for the filing, its page. Code checks that the quote really is in the source.
3. **Decide.** Plain code, not the AI, converts the units and gives each line one verdict: Sources agree, Real disagreement, Missing from the ledger, or Same fact, different label.
4. **Save.** SQLite (a small database kept in one file) stores the result, the queue of disagreements waiting for review, and an audit trail, a record of what happened.
5. **Review.** A person settles each real disagreement in the Streamlit app, the project's web page. Until then the answer is marked provisional (waiting for a person). Their decision recomputes the answer and is logged in the audit trail.

Why it is split this way:

- **The AI only reads.** Every number comes with its source, page and exact quote, so any answer can be traced back.
- **Code decides.** Verdicts are plain Python with a fixed tolerance, so they are repeatable and can be tested without calling a model.
- **A person settles conflicts.** Only real disagreements reach the review queue.

## Diagrams

All five are also in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), with notes.

### System design

![System design: a request enters a FastAPI service, an orchestrator has AI models plan and read through a gateway, plain code decides verdicts, results are saved in SQLite, and a Streamlit app lets a person resolve conflicts; a separate benchmark runner builds the public results pages.](docs/img/system-design.png)

Only step 2 calls an AI model. Everything after it is ordinary code. [Vector version](docs/img/system-design.svg).

### Request flow

![Request flow: eleven numbered steps from a client posting a question, through planning, two AI workers, classification and the formula check, to saving and returning the answer, then a person resolving a conflict and the answer being recomputed and logged.](docs/img/request-flow.png)

Steps 1 to 8 happen inside one HTTP request. Steps 9 to 11 happen later, when a person acts. [Vector version](docs/img/request-flow.svg).

### Data model

![Data model: three SQLite tables, results, reviews and audit, and the Pydantic models stored inside each result.](docs/img/data-model.png)

Three tables, and inside each saved result every claim keeps its source, page and quote. [Vector version](docs/img/data-model.svg).

### Tech stack

![Tech stack: five stages (inputs, AI reads, code decides, store, serve), each listing the libraries and services used, plus a build and test strip.](docs/img/tech-stack.png)

Tests run offline, with every model call mocked. [Vector version](docs/img/tech-stack.svg).

### Scalability

![Scalability: the system as built, with four limits marked A to D, above a dashed design with a load balancer, API replicas, a job queue, a worker pool, a shared rate limiter, Postgres and object storage.](docs/img/scalability.png)

The top half is built. The dashed half is a design and **is not built**. The measured speedup from running workers in parallel is only 1.12x, because the model's rate limit is the bottleneck, not the code. [Vector version](docs/img/scalability.svg).

## For engineers

| Plain label | Name in the code |
|---|---|
| Real disagreement | `SOURCE_CONFLICT` |
| Sources agree | `CONFIRMED_MATCH` |
| Missing from the ledger | `SILENT_OMISSION` |
| Same fact, different label | `SCHEMA_DRIFT` |
| Quote check | `grounding` |
| Planted-error cases | dirty split (`evals/dataset/dirty_split.json`) |

- [Design decisions](docs/adr/)
- [Glossary of terms](CONTEXT.md)
- [Full evaluation report](evals/reports/report.md)
- [Walkthrough notebook](notebooks/architecture_and_eval_walkthrough.ipynb)

## Limits

- This is a portfolio and research project, not a production system.
- The correct line items and formulas were drafted by Claude and reviewed by a person.
- An answer counts as correct if it is within 0.5% of the reference or within its printed rounding. That is loose for small ratios: an answer of 0.01 accepts anything from 0.005 to 0.015.
- The two answers that cannot be matched are financebench_id_04980 ($4.60 against 4.6250) and financebench_id_05718 ($0.40 against 0.3890).
- The table-of-contents method for finding the right page was tuned on these same filings, with no holdout (no filings set aside to test it on).

## Run it

Python 3.12 and [uv](https://docs.astral.sh/uv/). Nothing below needs an API key.

```bash
uv sync
uv run pytest                    # offline: every model call is mocked
uv run streamlit run ui/app.py   # the dashboard and the review queue, at 127.0.0.1:8501
uv run python -m evals.page      # rebuild the static results page, docs/index.html
```

The hosted demo replays recorded runs. The Docker image runs the API service, not the dashboard:

```bash
docker build -t agentic-truth-reconciler .
docker run -p 127.0.0.1:8000:8000 -v reconciler-data:/app/data agentic-truth-reconciler   # http://127.0.0.1:8000/docs
```

The API has no authentication, so publish its port only to a trusted network. Its `resume` and `live` modes spend your model key and answer 403 unless the server is started with `RECONCILER_ALLOW_LIVE=1`.

To record new model calls, put a [Gemini key](https://aistudio.google.com/) in `.env` as `GEMINI_API_KEY`, then run `uv run python -m evals.run --live --resume`. Terms such as Case, Claim and Provisional are defined in [CONTEXT.md](CONTEXT.md).

## Repository layout

- `src/agentic_truth_reconciler/`: the engine. `orchestrator/` plans and dispatches workers, `agents/` holds the worker, merger and classifier, `llm.py` is the model gateway (record, replay, pacing, retries), `store.py` is SQLite, and `api.py` is the FastAPI service.
- `evals/`: the benchmark runner, the baseline, the retrieval tests, the recorded model calls, and the generators for the results pages.
- `ui/app.py`: the Streamlit app (dashboard and review queue).
- `docs/`: the published results page and dashboard, the diagrams and the [architecture write-up](docs/ARCHITECTURE.md).
- `tests/` and `tests_e2e/`: offline unit tests, and a browser test of the app.
- `notebooks/`: the walkthrough notebook.

## Data and licence

Questions, evidence excerpts and answers are adapted from [PatronusAI/financebench](https://huggingface.co/datasets/PatronusAI/financebench) (Islam et al., 2023), licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so the data under `evals/dataset/` and `evals/recorded_responses/` stays non-commercial. This project is not affiliated with Patronus AI.

The code is released under the [MIT licence](LICENSE). Built by Jash Prakash Rana.
