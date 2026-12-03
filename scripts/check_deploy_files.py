#!/usr/bin/env python3
"""Fails when a file the Linux container runs or reads could break a deployment.

The 2026-12-02 outage: a Windows checkout turned docker/entrypoint.sh into CRLF, the image was
built from that upload, and every container start failed with "exec ... bunyan-entrypoint: No such
file or directory" (the kernel looked for "/bin/sh\\r"). This check runs in CI and in
scripts/railway_deploy.py before every upload.

    python scripts/check_deploy_files.py [repo_dir]

Checks:
- every LF-only file (see LF_PATTERNS) has no CR, both in the working tree and in git's index
- .gitattributes keeps those files LF on every checkout (git check-attr eol = lf)
- docker/entrypoint.sh starts with "#!/bin/sh" and is executable in git (mode 100755)
- the Dockerfile strips CR from the entrypoint, checks it, and still has its health check
- railway.json is valid JSON with the Dockerfile builder and the /health path
"""

from __future__ import annotations

import fnmatch
import json
import subprocess
import sys
from pathlib import Path

LF_PATTERNS = ("*.sh", "Dockerfile", ".dockerignore", "docker/*", "compose.yaml", "railway.json", "scripts/*.py")
ENTRYPOINT = "docker/entrypoint.sh"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout


def lf_files(repo: Path) -> list[str]:
    tracked = _git(repo, "ls-files").splitlines()
    return sorted(f for f in tracked
                  if any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(Path(f).name, p) for p in LF_PATTERNS))


def problems(repo: Path, legacy: bool = False) -> list[str]:
    """Everything that is wrong. With legacy=True (a release made before .gitattributes existed,
    e.g. a rollback target) only what breaks a container is checked: CR bytes and the shebang."""
    repo = Path(repo).resolve()
    found: list[str] = []
    files = lf_files(repo)
    if ENTRYPOINT not in files:
        found.append(f"{ENTRYPOINT} is not tracked by git")
    for name in files:
        path = repo / name
        if path.is_file() and b"\r" in path.read_bytes():
            found.append(f"{name}: CRLF line endings in the working tree (the upload would carry them)")
        staged = subprocess.run(["git", "show", f":{name}"], cwd=repo, capture_output=True).stdout
        if b"\r" in staged:
            found.append(f"{name}: CRLF line endings stored in git")
        eol = _git(repo, "check-attr", "eol", "--", name).strip().rsplit(": ", 1)[-1]
        if eol != "lf" and not legacy:
            found.append(f"{name}: .gitattributes does not keep it LF (eol: {eol})")

    entry = repo / ENTRYPOINT
    if entry.is_file():
        first = entry.read_bytes().split(b"\n", 1)[0]
        if first != b"#!/bin/sh":
            found.append(f"{ENTRYPOINT}: first line is {first!r}, expected b'#!/bin/sh'")
    if legacy:
        return found
    mode = _git(repo, "ls-files", "-s", "--", ENTRYPOINT).split(" ", 1)[0]
    if mode != "100755":
        found.append(f"{ENTRYPOINT}: git mode {mode or 'missing'}, expected 100755 (executable)")

    dockerfile = (repo / "Dockerfile").read_text(encoding="utf-8")
    for needle, why in [
        ("COPY docker/entrypoint.sh /usr/local/bin/bunyan-entrypoint", "copies the entrypoint"),
        ("sed -i 's/\\r$//' /usr/local/bin/bunyan-entrypoint", "strips CR from the entrypoint"),
        ("sh -n /usr/local/bin/bunyan-entrypoint", "checks the entrypoint's syntax at build time"),
        ('ENTRYPOINT ["bunyan-entrypoint"]', "starts through the entrypoint"),
        ("/health", "has its health check"),
    ]:
        if needle not in dockerfile:
            found.append(f"Dockerfile no longer {why}: missing {needle!r}")

    try:
        config = json.loads((repo / "railway.json").read_text(encoding="utf-8"))
        build, deploy = config.get("build", {}), config.get("deploy", {})
        if build.get("builder") != "DOCKERFILE" or build.get("dockerfilePath") != "Dockerfile":
            found.append("railway.json: build must use the Dockerfile builder with dockerfilePath 'Dockerfile'")
        if deploy.get("healthcheckPath") != "/health":
            found.append("railway.json: deploy.healthcheckPath must be '/health'")
    except (OSError, ValueError) as exc:
        found.append(f"railway.json: {exc}")
    return found


def main(argv: list[str]) -> int:
    repo = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    found = problems(repo)
    if found:
        print("Deployment files are not safe to deploy:")
        for line in found:
            print(f"  - {line}")
        return 1
    print(f"Deployment files OK: {len(lf_files(repo))} LF-only files, executable entrypoint, Dockerfile safeguards.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
