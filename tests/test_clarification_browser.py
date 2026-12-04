"""Clarification answers through the real React UI and backend, in Chromium.

Regression for the live bug of 2026-12-04: after the answers were sent (200, saved), the mock
analyst asked again and the button stayed on "جاري الإرسال…" for ever. Runs
tests/e2e/live/clarification.mjs against the backend serving the built frontend, in guest mode,
with the mock analyst and the real QA. Needs Node.js, the QA suite's Playwright and a production
frontend build that talks to the backend, as in the Dockerfile:
    cd frontend && VITE_API_MODE=http VITE_API_BASE_URL= npm run build
Skipped without them.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "tests" / "e2e"
DIST = ROOT / "frontend" / "dist"
EVIDENCE = Path(os.environ.get("CLARIFICATION_EVIDENCE_DIR", E2E / "reports" / "clarification"))

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not (E2E / "node_modules" / "@playwright" / "test").exists()
    or not (DIST / "index.html").exists(),
    reason="needs Node.js, the QA suite's Playwright and a frontend build (cd frontend && npm run build)",
)


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**os.environ,
           "BUNYAN_AUTH": "guest", "BUNYAN_SESSION_SECRET": "clarification-test-secret-0123456789abcdef",
           "BUNYAN_COOKIE_SECURE": "false", "BA_MODE": "mock", "BUNYAN_FRONTEND_DIR": str(DIST),
           "BUNYAN_DATA_DIR": str(tmp_path_factory.mktemp("data")),
           "BUNYAN_MAX_PROJECTS_PER_USER_PER_DAY": "50", "BUNYAN_MAX_ANALYSES_PER_USER_PER_DAY": "50",
           "BUNYAN_MAX_REQUESTS_PER_MINUTE": "600"}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1",
                             "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if httpx.get(base + "/health").status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)
    else:
        proc.kill()
        pytest.fail("backend did not start")
    yield base
    proc.terminate()
    proc.wait(timeout=10)


@pytest.mark.parametrize("scenario", ["journey", "error", "timeout", "double"])
def test_clarification_never_leaves_the_button_stuck(server, scenario):
    env = {**os.environ, "BASE_URL": server, "SCENARIO": scenario, "OUT": str(EVIDENCE)}
    done = subprocess.run(["node", str(E2E / "live" / "clarification.mjs")], cwd=E2E, env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
    assert lines, f"no result:\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}"
    result = json.loads(lines[-1])
    assert result["status"] == "passed", "\n".join(result["problems"])
