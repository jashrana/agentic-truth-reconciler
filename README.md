# Agentic Truth Reconciler

Compares an SEC annual report (10-K) with a second record, lets ordinary code decide whether the numbers disagree, and sends real conflicts to a human reviewer. The model plans, reads and quotes; code makes every verdict.

For example: the filing says Lockheed Martin's FY2020 net sales were $65,398M; the second record says $62,789M (an error we planted in a synthetic ledger). The tool flags the 4% gap, shows both verbatim quotes (the filing's with its page number), and asks a person which is right.

[Live demo](https://agentic-truth-reconciler.streamlit.app/) (may take about 30 seconds to wake) · [Results page](https://jashrana.github.io/agentic-truth-reconciler/) · [Walkthrough notebook](notebooks/architecture_and_eval_walkthrough.ipynb)

On 50 FinanceBench questions it answered 44 correctly against 36 for one prompt to one model (35/40 against 27/40 on the 40 cases that ran on a single model) and caught all 25 planted errors against 22. Read these with the limits: the second source is a synthetic ledger we built, we planted the errors ourselves, and there are only 8-9 cases per error type.

It is a portfolio and research demo, not a production system.

![The dashboard's overview: accuracy, error detection, cost and grounding, each beside its caveat](docs/img/overview.png)

*Overview: the headline numbers, each with the caveat that changes how to read it.*

![One conflict in the case explorer: the plan, then Source A and Source B side by side with their quotes](docs/img/case-conflict.png)

*One conflict, step by step: both sources' values and verbatim quotes, the verdict, and the provisional value.*

![The review queue: the same conflict waiting for a person to approve a source or type a value](docs/img/review-queue.png)

*Review queue: a person resolves the conflict, and the answer is recomputed.*

## How it works

1. **Plan.** One model call turns the question into line-item keys and a formula, so the workers cannot disagree on names.
2. **Extract.** One worker per source, in parallel. Every claim carries its source id, page and a verbatim quote that must appear in the source.
3. **Classify with code.** Units are normalised, then each line is exactly one of `CONFIRMED_MATCH`, `SOURCE_CONFLICT`, `SILENT_OMISSION` or `SCHEMA_DRIFT`. No model makes the verdict.
4. **Resolve.** A conflict gives a provisional answer and joins a review queue; a person's resolution recomputes the answer and is written to an audit trail.

Design decisions are in [docs/adr](docs/adr/).

## Limits

- The correct line items and formulas were drafted by Claude and reviewed by a person.
- An answer counts as correct if it is within 0.5% of the reference or within its printed rounding. That is loose for small ratios: an answer of 0.01 accepts anything from 0.005 to 0.015.
- The two answers that cannot be matched are financebench_id_04980 ($4.60 against 4.6250) and financebench_id_05718 ($0.40 against 0.3890).

The full report, with every caveat beside its number, is [evals/reports/report.md](evals/reports/report.md).

## Run it

Python 3.12 and [uv](https://docs.astral.sh/uv/). Nothing below needs an API key.

```bash
uv sync
uv run pytest                    # offline: every model call is mocked
uv run streamlit run ui/app.py   # the dashboard and the review queue, at 127.0.0.1:8501
uv run python -m evals.page      # rebuild the static results page, docs/index.html
```

The hosted demo replays recorded runs; it makes no live model calls. The Docker image runs the API service, not the dashboard:

```bash
docker build -t agentic-truth-reconciler .
docker run -p 127.0.0.1:8000:8000 -v reconciler-data:/app/data agentic-truth-reconciler   # http://127.0.0.1:8000/docs
```

The API has no authentication, so publish its port only to a trusted network. Its `resume` and `live` modes spend your model key and answer 403 unless the server is started with `RECONCILER_ALLOW_LIVE=1`.

To record new model calls, put a [Gemini key](https://aistudio.google.com/) in `.env` as `GEMINI_API_KEY`, then run `uv run python -m evals.run --live --resume`. Terms such as Case, Claim and Provisional are defined in [CONTEXT.md](CONTEXT.md).

## Data and licence

Questions, evidence excerpts and answers are adapted from [PatronusAI/financebench](https://huggingface.co/datasets/PatronusAI/financebench) (Islam et al., 2023), licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so the data under `evals/dataset/` and `evals/recorded_responses/` stays non-commercial. This project is not affiliated with Patronus AI.

The code is released under the [MIT licence](LICENSE). Built by Jash Prakash Rana.
