"""Browser test of the Streamlit app, driven by playwright-cli. Not collected by pytest.

uv run python tests_e2e/run_e2e.py

Needs playwright-cli on PATH (npm install -g @playwright/cli). It starts the app on port 8765 with a
throwaway review database that holds one replayed conflict, runs tests_e2e/checks.js in a browser, saves
screenshots to docs/img/, and stops the server and the browser even if a check fails.
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from agentic_truth_reconciler.llm import LLM, load_models
from agentic_truth_reconciler.models import Case
from agentic_truth_reconciler.orchestrator.pipeline import run_case
from agentic_truth_reconciler.store import Store

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "docs" / "img"
PORT, SESSION, CONFLICT_CASE = 8765, "e2e", "financebench_id_04412"
BASE = f"http://127.0.0.1:{PORT}"


def seed(db: Path) -> None:
    """One recorded conflict in the review queue, replayed offline."""
    cases = json.loads((ROOT / "evals" / "dataset" / "dirty_split.json").read_text(encoding="utf-8"))
    case = Case.model_validate(next(c for c in cases if c["case_id"] == CONFLICT_CASE))
    llm = LLM("replay", ROOT / "evals" / "recorded_responses")
    with tempfile.TemporaryDirectory() as scratch:
        result = asyncio.run(run_case(case, llm, load_models(), "e2e", Path(scratch)))
    Store(db).save_result(result)


def wait_until_healthy(server: subprocess.Popen, seconds: int = 90) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f"streamlit exited with {server.returncode}")
        try:
            if urllib.request.urlopen(f"{BASE}/_stcore/health", timeout=2).read() == b"ok":
                return
        except OSError:
            time.sleep(0.5)
    raise TimeoutError("streamlit did not become healthy")


def listener() -> str | None:
    """PID listening on our port (Windows), for when killing uv's process tree misses streamlit."""
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, check=False).stdout
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1].endswith(f":{PORT}") and parts[3] == "LISTENING":
            return parts[4]
    return None


def stop(server: subprocess.Popen) -> None:
    if server.poll() is None:
        if sys.platform == "win32":  # uv starts streamlit as a child, so end the whole tree
            subprocess.run(["taskkill", "/PID", str(server.pid), "/T", "/F"], capture_output=True, check=False)
        else:
            server.terminate()
    server.wait(timeout=15)
    if sys.platform == "win32" and (pid := listener()):
        subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, check=False)


def run_checks(cli: str, work: Path) -> list[list]:
    script = (ROOT / "tests_e2e" / "checks.js").read_text(encoding="utf-8")
    script = script.replace("__BASE__", BASE).replace("__OUT__", IMAGES.as_posix())
    path = work / "checks.js"
    path.write_text(script, encoding="utf-8")
    subprocess.run([cli, f"-s={SESSION}", "open", "about:blank"], capture_output=True, check=True, timeout=120)
    done = subprocess.run(
        [cli, f"-s={SESSION}", "--raw", "run-code", f"--filename={path}"],
        capture_output=True, text=True, encoding="utf-8", check=False, timeout=300,
    )
    out = done.stdout.strip()
    if done.returncode or not out.startswith('"'):
        raise RuntimeError(f"playwright-cli failed:\n{out}\n{done.stderr}")
    return json.loads(json.loads(out))["results"]


def main() -> int:
    cli = shutil.which("playwright-cli")
    if not cli:
        print("playwright-cli is not on PATH: npm install -g @playwright/cli")
        return 2
    IMAGES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        db = Path(work) / "e2e.db"
        seed(db)
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"} | {"RECONCILER_DB": str(db)}
        server = subprocess.Popen(
            ["uv", "run", "streamlit", "run", "ui/app.py", "--server.headless", "true", "--server.port", str(PORT)],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            wait_until_healthy(server)
            results = run_checks(cli, Path(work))
        finally:
            subprocess.run([cli, f"-s={SESSION}", "close"], capture_output=True, check=False)
            stop(server)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  (' + detail + ')' if detail else ''}")
    failed = [name for name, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed; screenshots in {IMAGES.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
