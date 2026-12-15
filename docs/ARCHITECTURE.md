# Architecture

How Agentic Truth Reconciler is put together, from the big picture down to what would change to run it at larger scale. The first diagram, the idea in one line, is in the [README](../README.md).

## 1. System design

![System design: a request enters a FastAPI service, an orchestrator has AI models plan and read through a gateway, plain code decides verdicts, results are saved in SQLite, and a Streamlit app lets a person resolve conflicts; a separate benchmark runner builds the public results pages.](img/system-design.png)

Five steps in a request. Only step 2 calls an AI model. Everything after it is ordinary code. A solid arrow is part of a request or a benchmark run. A dashed arrow is used only in live mode, when the real model is called. [Vector version](img/system-design.svg).

## 2. Request flow

![Request flow: eleven numbered steps from a client posting a question, through planning, two AI workers, classification and the formula check, to saving and returning the answer, then a person resolving a conflict and the answer being recomputed and logged.](img/request-flow.png)

Steps 1 to 8 happen inside one HTTP request. Steps 9 to 11 happen later, whenever a person opens the review queue. A resolved review recomputes the answer and adds a row to the audit table. [Vector version](img/request-flow.svg).

## 3. Data model

![Data model: three SQLite tables, results, reviews and audit, and the Pydantic models stored inside each result.](img/data-model.png)

Three tables. `results` holds each run as JSON. `reviews` is the human review queue, with one row per conflicting line. `audit` records every event. The audit table links to a run by `run_id` only, with no foreign key. Inside a saved result, each claim keeps its source, page and word-for-word quote, so any answer can be traced back. [Vector version](img/data-model.svg).

## 4. Tech stack

![Tech stack: five stages (inputs, AI reads, code decides, store, serve), each listing the libraries and services used, plus a build and test strip.](img/tech-stack.png)

Within a request, only the AI reads stage calls a model. Tests run offline with the model calls mocked. [Vector version](img/tech-stack.svg).

## 5. Scalability

![Scalability: the system as built, with four limits marked A to D, above a dashed design with a load balancer, API replicas, a job queue, a worker pool, a shared rate limiter, Postgres and object storage.](img/scalability.png)

What works today: workers run in parallel, one per source, with five slots. Every run writes to its own scratch folder, so runs share no state. The model-call limits are settings, not code.

What limits it, measured on the 50-case benchmark:
- Running the workers in parallel gave a speedup of only 1.12x, because the free-tier rate limit (3 calls at once, 4.5 seconds apart) is the bottleneck.
- A case takes 6.7 seconds at the median and 65.4 seconds at the 95th percentile. `POST /reconcile` holds the request open for all of it.
- SQLite is one file on one machine, the call limits apply per process, and worker files live on local disk.

The dashed half is a design. **None of it is built.** The four letters match the four limits: A moves SQLite to Postgres, B adds a job queue and polling so requests stop waiting, C shares the rate limit across workers, and D moves worker files to shared storage. [Vector version](img/scalability.svg).
