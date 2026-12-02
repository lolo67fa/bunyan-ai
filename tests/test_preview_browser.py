"""The preview, as a guest sees it, in real Chromium (tests/e2e/live/preview_render.mjs).

Starts the real backend in guest mode (signed SameSite=Lax cookie, sandboxed preview) and checks
that each generated app is visible and usable in the frame the React app uses, in its own tab, at
desktop and phone width, and from the downloaded ZIP. This is the browser-level regression for the
blank preview that passed the 8 functional checks. Needs Node.js and the QA suite's Chromium
(tests/e2e: npm ci && npx playwright install chromium); skipped without them.
"""

import io
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "tests" / "e2e"
SCRIPT = E2E / "live" / "preview_render.mjs"
SAMPLES = ROOT / "backend" / "agents" / "business_analyst" / "samples" / "inputs"
EVIDENCE = Path(os.environ.get("PREVIEW_EVIDENCE_DIR", E2E / "reports" / "preview-render"))


def sample(name):
    return json.loads((SAMPLES / f"{name}.json").read_text(encoding="utf-8"))["idea"]


BOOKING_AR = sample("scenario_c_booking_ar")
BOOKING_EN = sample("appointment_booking_en")
INVENTORY_AR = sample("scenario_b_inventory_ar")
TASKS_EN = "A simple task manager with a title, due date and status"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not (E2E / "node_modules" / "@playwright" / "test").exists(),
    reason="needs Node.js and the QA suite's Playwright (tests/e2e: npm ci && npx playwright install chromium)",
)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    port = free_port()
    env = {**os.environ,
           "BUNYAN_AUTH": "guest", "BUNYAN_SESSION_SECRET": "preview-browser-test-secret-0123456789abcdef",
           "BUNYAN_COOKIE_SECURE": "false", "BA_MODE": "mock", "BUNYAN_QA": "off",
           "BUNYAN_DATA_DIR": str(tmp_path_factory.mktemp("data")),
           "BUNYAN_MAX_PROJECTS_PER_USER_PER_DAY": "50", "BUNYAN_MAX_ANALYSES_PER_USER_PER_DAY": "50",
           "BUNYAN_MAX_REQUESTS_PER_MINUTE": "600"}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1",
                             "--port", str(port)], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if httpx.get(base + "/health").status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)
    else:
        proc.kill()
        pytest.fail("backend did not start: " + proc.stdout.read().decode(errors="replace")[-2000:])
    yield base
    proc.terminate()
    proc.wait(timeout=10)


def render(base, mode, viewport, idea=BOOKING_AR, file_url=None, label="", requirements=None):
    out = EVIDENCE / (label or f"{mode}-{viewport}")
    env = {**os.environ, "BASE_URL": base, "IDEA": idea, "MODE": mode, "VIEWPORT": viewport, "OUT": str(out)}
    if file_url:
        env["FILE_URL"] = file_url
    if requirements:
        env["REQUIREMENTS_JSON"] = str(requirements)
    done = subprocess.run(["node", str(SCRIPT)], cwd=E2E, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=240)
    lines = [ln for ln in done.stdout.splitlines() if ln.startswith("{")]
    assert lines, f"no result from preview_render.mjs:\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}"
    result = json.loads(lines[-1])
    assert result["status"] == "passed", "\n".join(result["problems"]) + f"\n(evidence in {out})"
    return result


@pytest.mark.parametrize("mode,viewport,idea", [
    ("iframe", "desktop", BOOKING_AR),   # the live bug: Arabic appointment booking in the preview frame
    ("iframe", "mobile", BOOKING_AR),
    ("tab", "desktop", BOOKING_AR),      # "open in a new tab"
    ("iframe", "desktop", BOOKING_EN),
    ("iframe", "mobile", INVENTORY_AR),
    ("iframe", "desktop", TASKS_EN),
], ids=["booking-ar-frame-desktop", "booking-ar-frame-mobile", "booking-ar-tab", "booking-en-frame",
        "inventory-ar-frame-mobile", "tasks-en-frame"])
def test_guest_sees_a_working_app_in_the_preview(server, mode, viewport, idea, request):
    result = render(server, mode, viewport, idea, label=request.node.callspec.id)
    assert result["checks"]["title_visible"] == "passed"
    assert result["checks"]["created_record_visible"] == "passed"


def test_downloaded_zip_opens_as_the_same_working_app(server, tmp_path):
    browser = httpx.Client(base_url=server, headers={"Origin": server})
    pid = browser.post("/projects", json={"prompt": BOOKING_AR}).json()["project_id"]
    assert browser.post(f"/projects/{pid}/approve", json={"approved": True}).status_code == 200
    for _ in range(300):
        if browser.get(f"/projects/{pid}").json()["status"] in ("completed", "failed"):
            break
        time.sleep(0.2)
    archive = zipfile.ZipFile(io.BytesIO(browser.get(f"/projects/{pid}/download").content))
    archive.extractall(tmp_path)
    render(server, "file", "desktop", file_url=(tmp_path / "app" / "index.html").as_uri(), label="zip-standalone",
           requirements=tmp_path / "requirements.json")
