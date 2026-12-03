#!/usr/bin/env python3
"""Safe, repeatable production deployment of BUNYAN AI to Railway (docs/DEPLOY-RUNBOOK.md).

    python scripts/railway_deploy.py check  [--commit SHA]          # read-only pre-deployment checks
    python scripts/railway_deploy.py deploy --commit SHA --confirm bunyan-club-demo/bunyan/production
    python scripts/railway_deploy.py smoke  [--base URL]            # post-deployment checks on the live site
    python scripts/railway_deploy.py container-smoke --image TAG [--health-only]   # CI: the built image

Rollback = `deploy` with the last known good commit (docs/deploy/RELEASES.md). It rebuilds that
commit from git, so it never depends on an old deployment still being listed by Railway. The
volume, variables and signing secret belong to the service and are never touched by this script.

Needs git, Python 3.10+, and for check/deploy the Railway CLI, signed in by a person (`railway
login`; set RAILWAY_CLI if it is not on PATH). No variable value is ever printed. No paid API call
is made: the smoke test uses the free mock analyst and fails if any paid feature is switched on.
"""

from __future__ import annotations

import argparse
import http.cookiejar
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from check_deploy_files import problems as deploy_file_problems  # noqa: E402

PROJECT = "bunyan-club-demo"
PROJECT_ID = "33711dc5-8718-41bc-86a9-7b0c56a40813"
SERVICE = "bunyan"
ENVIRONMENT = "production"
CONFIRM = f"{PROJECT}/{SERVICE}/{ENVIRONMENT}"
BASE = "https://bunyan-production-dfa4e72b.up.railway.app"
VOLUME_MOUNT = "/data"
RELEASES = REPO / "docs" / "deploy" / "RELEASES.md"
SMOKE_IDEA = "أبغى موقع بسيط لإدارة الحجوزات، أضيف حجز جديد، أشوف الحجوزات، أعدل الموعد وألغي الحجز."


class CheckFailed(Exception):
    pass


def say(ok: bool, text: str) -> bool:
    print(("  ✓ " if ok else "  ✗ ") + text)
    return ok


# ---------- pure checks (unit-tested in tests/test_deploy_safety.py) ----------

def variable_problems(variables: dict) -> list[str]:
    """What must hold for the public guest demo. Only names and safe switches are reported."""
    found = []
    if variables.get("BUNYAN_AUTH") != "guest":
        found.append("BUNYAN_AUTH must be 'guest' (the public demo)")
    if len(variables.get("BUNYAN_SESSION_SECRET", "")) < 32:
        found.append("BUNYAN_SESSION_SECRET must be set (at least 32 characters); guest cookies are signed with it")
    if variables.get("BA_MODE", "mock") != "mock":
        found.append("BA_MODE must be 'mock': no paid analysis on the public demo")
    if variables.get("ANTHROPIC_API_KEY"):
        found.append("ANTHROPIC_API_KEY is set: paid AI must stay switched off")
    if variables.get("BUNYAN_LLM_ACCESS", "off") not in ("", "off"):
        found.append("BUNYAN_LLM_ACCESS is switched on: paid AI must stay switched off")
    if variables.get("BUNYAN_REPAIR", "restore") == "llm":
        found.append("BUNYAN_REPAIR=llm: the paid AI repair must stay switched off")
    if variables.get("BUNYAN_TOTAL_LLM_BUDGET_USD"):
        found.append("BUNYAN_TOTAL_LLM_BUDGET_USD is set: the paid-AI ledger must not be activated here")
    if variables.get("BUNYAN_QA", "on") == "off":
        found.append("BUNYAN_QA=off: QA and the preview check would not run")
    return found


def preview_problems(headers: dict, html: str) -> list[str]:
    """The preview must be one self-contained, sandboxed document (PR #27)."""
    policy = headers.get("content-security-policy", "")
    found = []
    if re.search(r"<script[^>]+src=", html):
        found.append("preview links a script file (a sandboxed preview cannot load it for a guest)")
    if re.search(r"<link[^>]+stylesheet", html):
        found.append("preview links a stylesheet (a sandboxed preview cannot load it for a guest)")
    if not policy.startswith("sandbox allow-scripts allow-forms allow-modals;"):
        found.append("preview CSP no longer starts with the sandbox")
    if policy.count("'sha256-") != 2:
        found.append("preview CSP does not allow exactly its inline script and style by hash")
    if "'unsafe-inline'" in policy or "allow-same-origin" in policy:
        found.append("preview CSP was weakened ('unsafe-inline' or allow-same-origin)")
    return found


def last_known_good(text: str) -> str | None:
    match = re.search(r"Last known good:\s*`([0-9a-f]{40})`", text)
    return match.group(1) if match else None


# ---------- helpers ----------

def run(cmd, cwd=None, check=True, timeout=600) -> str:
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)
    if check and done.returncode != 0:
        raise CheckFailed(f"{' '.join(map(str, cmd[:3]))} failed: {(done.stderr or done.stdout)[-400:].strip()}")
    return done.stdout


def railway(*args, cwd=None, timeout=600) -> str:
    cli = os.environ.get("RAILWAY_CLI") or shutil.which("railway")
    if not cli:
        raise CheckFailed("Railway CLI not found: install it, run `railway login`, or set RAILWAY_CLI")
    return run([cli, *args], cwd=cwd, timeout=timeout)


def railway_json(*args, cwd=None):
    out = railway(*args, "--json", cwd=cwd)
    starts = [i for i in (out.find("{"), out.find("[")) if i >= 0]
    if not starts:
        raise CheckFailed(f"railway {' '.join(args)} returned no JSON")
    return json.loads(out[min(starts):])


def fetch(opener, url, data=None, origin=None, method=None, timeout=60):
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if origin:
        headers["Origin"] = origin
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers=headers, method=method)
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, dict((k.lower(), v) for k, v in resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict((k.lower(), v) for k, v in err.headers.items()), err.read()


def new_browser():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar)), jar


# ---------- pre-deployment ----------

def prepare_checkout(commit: str) -> Path:
    """A fresh checkout of exactly `commit`, with LF line endings whatever the machine's git settings."""
    run(["git", "fetch", "--quiet", "origin"], cwd=REPO)
    full = run(["git", "rev-parse", "--verify", f"{commit}^{{commit}}"], cwd=REPO).strip()
    folder = Path(tempfile.mkdtemp(prefix=f"bunyan-release-{full[:7]}-"))
    folder.rmdir()
    run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "worktree", "add", "--detach", str(folder), full],
        cwd=REPO)
    if run(["git", "rev-parse", "HEAD"], cwd=folder).strip() != full:
        raise CheckFailed("the release checkout is not at the requested commit")
    if run(["git", "status", "--porcelain"], cwd=folder).strip():
        raise CheckFailed("the release checkout is not clean")
    return folder


def pre_checks(commit: str | None) -> dict:
    print("Pre-deployment checks")
    info = {}
    failures = []
    if commit:
        folder = prepare_checkout(commit)
        info["checkout"], info["commit"] = folder, run(["git", "rev-parse", "HEAD"], cwd=folder).strip()
        say(True, f"clean checkout of {info['commit']} at {folder}")
        on_main = subprocess.run(["git", "merge-base", "--is-ancestor", info["commit"], "origin/main"],
                                 cwd=REPO).returncode == 0
        failures += [] if say(on_main, "commit is on origin/main") else ["commit is not on origin/main"]
        legacy = not (folder / ".gitattributes").exists()  # a release from before this hardening
        bad = deploy_file_problems(folder, legacy=legacy)
        label = ("deployment files: no CR bytes, valid entrypoint (release predates .gitattributes)" if legacy
                 else "deployment files: LF line endings, executable entrypoint, Dockerfile safeguards")
        failures += bad if not say(not bad, label) else []
        for line in bad:
            print("      " + line)
        if shutil.which("gh"):
            runs = json.loads(run(["gh", "api", f"repos/lolo67fa/bunyan-ai/commits/{info['commit']}/check-runs",
                                   "--jq", "[.check_runs[]|{name,conclusion}]"], cwd=REPO, check=False) or "[]")
            green = bool(runs) and all(r["conclusion"] == "success" for r in runs)
            listed = ", ".join("%s=%s" % (r["name"], r["conclusion"]) for r in runs) or "no runs"
            failures += [] if say(green, "CI on this commit: " + listed) else ["CI has not passed on this commit"]

    # Link the working folder explicitly to the expected target; never rely on an earlier link.
    target = info.get("checkout") or Path(tempfile.mkdtemp(prefix="bunyan-railway-check-"))
    info["linked"] = target
    railway("link", "--project", PROJECT_ID, "--service", SERVICE, "--environment", ENVIRONMENT, cwd=target)
    status = railway_json("status", cwd=target)
    names = (status.get("name"), [e["node"]["name"] for e in status.get("environments", {}).get("edges", [])])
    instances = [i["node"] for e in status["environments"]["edges"] if e["node"]["name"] == ENVIRONMENT
                 for i in e["node"]["serviceInstances"]["edges"]]
    service = next((i for i in instances if i.get("serviceName") == SERVICE), None)
    ok = names[0] == PROJECT and ENVIRONMENT in names[1] and service is not None
    failures += [] if say(ok, f"Railway target: project {names[0]}, environment {ENVIRONMENT}, service {SERVICE}") \
        else ["linked Railway project, environment or service is not the expected one"]
    active = (service or {}).get("activeDeployments") or []
    mounts = (active[0].get("meta") or {}).get("volumeMounts", []) if active else []
    failures += [] if say(VOLUME_MOUNT in mounts, f"persistent volume mounted at {VOLUME_MOUNT}") \
        else [f"no volume mounted at {VOLUME_MOUNT}"]
    info["current_deployment"] = active[0]["id"] if active else None
    say(True, f"current deployment (keep for the record): {info['current_deployment']}")

    variables = railway_json("variables", "--service", SERVICE, "--environment", ENVIRONMENT, cwd=target)
    bad = variable_problems(variables)
    failures += bad if not say(not bad, f"{len([k for k in variables if not k.startswith('RAILWAY_')])} variables; "
                                        "guest mode, signing secret and every paid AI feature switched off") else []
    for line in bad:
        print("      " + line)

    try:
        code = urllib.request.urlopen(BASE + "/health", timeout=20).status
    except (urllib.error.URLError, OSError):
        code = None
    say(code == 200, f"live site /health before deploying: {code}")
    info["failures"] = failures
    return info


# ---------- post-deployment ----------

def smoke(base: str = BASE, secure_cookie: bool = True, timeout: int = 900) -> list[str]:
    """Live checks with the free mock analyst. Returns the failures (empty when everything passed)."""
    print(f"Post-deployment checks on {base}")
    found = []

    def check(ok, text):
        if not say(ok, text):
            found.append(text)
        return ok

    owner, jar = new_browser()
    code, headers, body = fetch(owner, base + "/")
    check(code == 200 and b"<html" in body.lower(), f"homepage responds ({code})")
    cookie = next((c for c in jar if c.name == "bunyan_guest"), None)
    raw = headers.get("set-cookie", "")
    flags = all(x in raw.lower() for x in ("httponly", "samesite=lax")) and (("secure" in raw.lower()) or not secure_cookie)
    check(cookie is not None and flags, "guest session cookie issued (HttpOnly, SameSite=Lax" + (", Secure)" if secure_cookie else ")"))
    code, _, body = fetch(owner, base + "/llm-access")
    access = json.loads(body or b"{}") if code == 200 else {}
    check(code == 200 and access.get("enabled") is False, f"paid analyst switched off (/llm-access: {access})")

    code, _, body = fetch(owner, base + "/projects", {"prompt": SMOKE_IDEA}, origin=base)
    if not check(code == 201, f"project created ({code})"):
        return found
    pid = json.loads(body)["project_id"]
    project = json.loads(fetch(owner, f"{base}/projects/{pid}")[2])
    for _ in range(60):
        if project["status"] != "analyzing":
            break
        time.sleep(1)
        project = json.loads(fetch(owner, f"{base}/projects/{pid}")[2])
    check(project["status"] == "awaiting_approval", f"mock analysis ready for approval ({project['status']})")
    fetch(owner, f"{base}/projects/{pid}/approve", {"approved": True}, origin=base)
    deadline = time.time() + timeout
    while time.time() < deadline:
        project = json.loads(fetch(owner, f"{base}/projects/{pid}")[2])
        if project["status"] in ("completed", "failed"):
            break
        time.sleep(3)
    qa, metrics = project.get("qa") or {}, project.get("metrics") or {}
    check(project["status"] == "completed", f"pipeline completed ({project['status']}, error {project.get('error')})")
    check(qa.get("status") == "passed" and metrics.get("checks_passed") == metrics.get("checks_total") == 8,
          f"functional QA {metrics.get('checks_passed')}/{metrics.get('checks_total')} ({qa.get('status')})")
    check((qa.get("preview") or {}).get("status") == "verified",
          f"preview verification: {(qa.get('preview') or {}).get('status')} {(qa.get('preview') or {}).get('problems') or ''}")

    code, headers, body = fetch(owner, f"{base}/projects/{pid}/preview/")
    bad = preview_problems(headers, body.decode("utf-8", "replace"))
    check(code == 200 and not bad, f"generated app preview is self-contained and sandboxed ({code}) {'; '.join(bad)}")
    code, _, body = fetch(owner, f"{base}/projects/{pid}/download")
    names = zipfile.ZipFile(io.BytesIO(body)).namelist() if code == 200 else []
    check({"app/index.html", "app/style.css", "app/app.js", "requirements.json"} <= set(names),
          f"ZIP download ({code}, {len(names)} files)")

    other, _ = new_browser()
    fetch(other, base + "/")
    codes = [fetch(other, f"{base}/projects/{pid}{p}")[0] for p in ("", "/preview/", "/download")]
    check(codes == [404, 404, 404], f"another guest cannot reach the project {codes}")
    code = fetch(new_browser()[0], base + "/projects", {"prompt": "cross-site test"}, origin="https://evil.example")[0]
    check(code == 403, f"cross-site write refused ({code})")
    print(("All post-deployment checks passed." if not found else f"{len(found)} post-deployment check(s) FAILED.")
          + f" Test project: {pid}")
    return found


def wait_for(deployment: str, cwd: Path, minutes: int = 20) -> str:
    deadline = time.time() + minutes * 60
    while time.time() < deadline:
        rows = railway_json("deployment", "list", cwd=cwd)
        status = next((r["status"] for r in rows if r["id"] == deployment), "UNKNOWN")
        if status in ("SUCCESS", "FAILED", "CRASHED", "REMOVED"):
            return status
        time.sleep(10)
    return "TIMEOUT"


def rollback_help(failed_commit: str) -> None:
    good = last_known_good(RELEASES.read_text(encoding="utf-8")) if RELEASES.exists() else None
    print("\nROLLBACK (docs/DEPLOY-RUNBOOK.md, 'Rollback'):")
    if good and good != failed_commit:
        print(f"  python scripts/railway_deploy.py deploy --commit {good} --confirm {CONFIRM}")
    else:
        print("  the last known good commit is the one that just failed: see the runbook before redeploying")
    print("  or, if Railway still lists an earlier SUCCESS deployment: Deployments -> it -> Redeploy.")


def deploy(commit: str, confirm: str) -> int:
    if confirm != CONFIRM:
        print(f"Refusing to deploy: pass --confirm {CONFIRM}")
        return 2
    info = pre_checks(commit)
    folder = info.get("checkout")
    try:
        if info["failures"]:
            print("\nNot deploying: " + "; ".join(info["failures"]))
            return 1
        print(f"\nUploading {info['commit']} to {CONFIRM} (previous deployment {info['current_deployment']})")
        out = railway("up", "--detach", "--project", PROJECT_ID, "--service", SERVICE, "--environment", ENVIRONMENT,
                      cwd=folder, timeout=900)
        match = re.search(r"id=([0-9a-f-]{36})", out)
        if not match:
            print("Could not read the new deployment id from the CLI output:\n" + out[-500:])
            return 1
        deployment = match.group(1)
        status = wait_for(deployment, folder)
        print(f"Deployment {deployment}: {status}")
        if status != "SUCCESS":
            rollback_help(info["commit"])
            return 1
        for _ in range(36):
            try:
                if urllib.request.urlopen(BASE + "/health", timeout=10).status == 200:
                    break
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(5)
        failures = smoke()
        if failures:
            rollback_help(info["commit"])
            return 1
        print(f"\nRecord in docs/deploy/RELEASES.md: | {time.strftime('%Y-%m-%d')} | `{info['commit']}` | `{deployment}` | verified |")
        return 0
    finally:
        if folder:
            run(["git", "worktree", "remove", "--force", str(folder)], cwd=REPO, check=False)


# ---------- the built image, as Railway runs it (CI) ----------

def container_smoke(image: str, health_only: bool) -> int:
    name, port = f"bunyan-smoke-{os.getpid()}", "18080"
    env = {"PORT": "8080", "BUNYAN_AUTH": "guest", "BA_MODE": "mock", "BUNYAN_COOKIE_SECURE": "false",
           "BUNYAN_SESSION_SECRET": "ci-only-session-secret-0123456789abcdef"}
    cmd = ["docker", "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:8080", "-v", f"{name}-data:/data"]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]
    run(cmd + [image])
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                if urllib.request.urlopen(base + "/health", timeout=5).status == 200:
                    break
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(2)
        else:
            print(run(["docker", "logs", name], check=False)[-3000:])
            print("✗ the container never answered /health")
            return 1
        print(f"  ✓ {image}: the container started and /health answers")
        top = run(["docker", "top", name, "-eo", "user,args"], check=False).splitlines()
        server = next((line for line in top if "uvicorn" in line), "")
        print(f"  · server process (information): {server.strip() or 'not listed by docker top'}")
        if health_only:
            return 0
        failures = smoke(base, secure_cookie=False)
        if failures:
            print(run(["docker", "logs", name], check=False)[-3000:])
        return 1 if failures else 0
    finally:
        run(["docker", "rm", "-f", name], check=False)
        run(["docker", "volume", "rm", f"{name}-data"], check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check")
    p.add_argument("--commit")
    p = sub.add_parser("deploy")
    p.add_argument("--commit", required=True)
    p.add_argument("--confirm", required=True)
    p = sub.add_parser("smoke")
    p.add_argument("--base", default=BASE)
    p = sub.add_parser("container-smoke")
    p.add_argument("--image", required=True)
    p.add_argument("--health-only", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "check":
            info = pre_checks(args.commit)
            if info.get("checkout"):
                run(["git", "worktree", "remove", "--force", str(info["checkout"])], cwd=REPO, check=False)
            print("\nReady to deploy." if not info["failures"] else "\nNOT ready: " + "; ".join(info["failures"]))
            return 0 if not info["failures"] else 1
        if args.command == "deploy":
            return deploy(args.commit, args.confirm)
        if args.command == "smoke":
            return 1 if smoke(args.base) else 0
        return container_smoke(args.image, args.health_only)
    except CheckFailed as exc:
        print(f"✗ {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
