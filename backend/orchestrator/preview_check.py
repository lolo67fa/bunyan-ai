"""Preview rendering check: does the app the user will see in the preview render and work?

The 8 functional QA checks (backend/agents/qa_tester) serve the generated files from their own
plain server. They prove the app's logic, not what the preview delivers: a preview that cannot
load its files still passed 8/8 (the blank live preview). This check renders the preview page
exactly as the backend serves it (artifacts.build_preview_document and artifacts.preview_policy:
same document, same CSP sandbox) inside the same sandboxed frame as the React app, refuses every
second request as a cookieless sandboxed request is refused, and checks in Chromium that the app's
title, main button, table, styling and readable text are visible and that a record can be created
and deleted (tests/e2e/live/preview_render.mjs).

The result is reported next to the functional result, never folded into it:

- ``verified``: the preview rendered and worked
- ``failed``: it did not; ``problems`` says what was missing
- ``unavailable``: the check could not run (no Node.js or browser, a crash, a timeout)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from backend import artifacts

REPO_DIR = Path(__file__).resolve().parents[2]
E2E_DIR = REPO_DIR / "tests" / "e2e"
SCRIPT = E2E_DIR / "live" / "preview_render.mjs"
PREVIEW_CHECK_FILE = "preview_check.json"
EVIDENCE_DIRNAME = "preview_evidence"

VERIFIED, FAILED, UNAVAILABLE = "verified", "failed", "unavailable"


def check_preview(app_dir: Path, workdir: Path, timeout: int = 180) -> Dict[str, Any]:
    """Renders the preview of the app in ``app_dir``; writes and returns preview_check.json."""
    app_dir, workdir = Path(app_dir), Path(workdir)
    result: Dict[str, Any] = {"status": UNAVAILABLE, "problems": [], "checks": {},
                              "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    document = artifacts.build_preview_document(app_dir / "index.html", app_dir / "style.css", app_dir / "app.js")
    if document is None:
        result.update(status=FAILED, problems=[
            "The preview page could not be built: index.html does not link style.css and app.js "
            "in the expected way, so a guest's preview could not load them."])
        return _store(workdir, result)

    node = shutil.which("node")
    if node is None or not (E2E_DIR / "node_modules" / "@playwright" / "test").exists():
        result["problems"] = ["Node.js or the QA suite's Playwright is not installed."]
        return _store(workdir, result)

    with tempfile.TemporaryDirectory(prefix="bunyan-preview-") as tmp:
        page, evidence = Path(tmp) / "preview.html", Path(tmp) / "evidence"
        page.write_text(document.html, encoding="utf-8", newline="\n")
        env = {"PATH": os.environ.get("PATH", ""), "MODE": "document", "DOC_HTML": str(page),
               "DOC_POLICY": artifacts.preview_policy("ORIGIN", document), "OUT": str(evidence),
               "VIEWPORT": "desktop"}
        if (workdir / "requirements.json").is_file():
            env["REQUIREMENTS_JSON"] = str(workdir / "requirements.json")  # the same valid values as QA
        for key in ("PLAYWRIGHT_BROWSERS_PATH", "HOME", "USERPROFILE", "LOCALAPPDATA", "SYSTEMROOT", "TEMP", "TMP"):
            value = os.environ.get(key)
            if value:
                env[key] = value  # where Playwright keeps Chromium; no secrets are passed on
        try:
            done = subprocess.run([node, str(SCRIPT)], cwd=E2E_DIR, env=env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            result["problems"] = [f"The preview check did not finish within {timeout} s."]
            return _store(workdir, result)
        if '"status":"passed"' not in done.stdout:
            _keep_evidence(evidence, workdir / EVIDENCE_DIRNAME)  # screenshots only when it did not pass
    lines = [line for line in done.stdout.splitlines() if line.startswith("{")]
    if not lines:
        result["problems"] = ["The preview check produced no result: " + (done.stderr or done.stdout)[-300:].strip()]
        return _store(workdir, result)
    rendered = json.loads(lines[-1])
    if rendered.get("checks", {}).get("ran") == "failed":
        result.update(problems=rendered.get("problems", []), checks=rendered.get("checks", {}))
        return _store(workdir, result)
    result.update(status=VERIFIED if rendered.get("status") == "passed" else FAILED,
                  problems=rendered.get("problems", []), checks=rendered.get("checks", {}),
                  console_errors=rendered.get("console", []), failed_requests=rendered.get("failedRequests", []))
    return _store(workdir, result)


def summary(result: Dict[str, Any]) -> Dict[str, Any]:
    """What project["qa"]["preview"] keeps."""
    return {"status": result["status"], "problems": result.get("problems", [])[:5]}


def _keep_evidence(source: Path, target: Path) -> None:
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True)
        for item in source.glob("*.png"):
            shutil.copy2(item, target / item.name)


def _store(workdir: Path, result: Dict[str, Any]) -> Dict[str, Any]:
    (workdir / PREVIEW_CHECK_FILE).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
