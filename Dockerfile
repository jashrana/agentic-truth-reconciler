# FastAPI service. Replays recorded model calls. mode=live also needs GEMINI_API_KEY and
# RECONCILER_ALLOW_LIVE=1, and spends that key for any client that can reach the port.
#   docker build -t agentic-truth-reconciler .
#   docker run -p 127.0.0.1:8000:8000 -v reconciler-data:/app/data agentic-truth-reconciler
# Then open http://localhost:8000/docs
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
WORKDIR /app

# Dependencies first, so editing source does not reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev

# What POST /reconcile replays: the benchmark cases and their recorded model calls.
COPY evals/dataset ./evals/dataset
COPY evals/recorded_responses ./evals/recorded_responses

# The app user writes reviews (data), worker files (.scratch) and, in live mode, recordings.
RUN useradd --create-home app && mkdir data .scratch \
 && chown -R app data .scratch evals/recorded_responses
USER app
EXPOSE 8000
# The API has no authentication: publish the port only to a trusted network.
CMD ["uvicorn", "agentic_truth_reconciler.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
