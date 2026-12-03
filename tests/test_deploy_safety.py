"""Deployment safety checks (scripts/check_deploy_files.py, scripts/railway_deploy.py).

The 2026-12-02 outage came from a CRLF docker/entrypoint.sh in a Windows upload. These tests
prove the checks catch that, and that the deploy script refuses paid AI or a missing secret.
No network, Docker or Railway needed.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_deploy_files  # noqa: E402
import railway_deploy  # noqa: E402

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")


@needs_git
def test_this_repository_is_safe_to_deploy():
    assert check_deploy_files.problems(REPO) == []


def copy_repo(tmp_path):
    """A small git repo with this repository's deployment files, committed with LF."""
    files = [".gitattributes", "Dockerfile", ".dockerignore", "compose.yaml", "railway.json", "docker/entrypoint.sh"]
    for name in files:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((REPO / name).read_bytes().replace(b"\r\n", b"\n"))
    git = lambda *a: subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=tmp_path, check=True,
                                    capture_output=True)
    git("init", "-q")
    git("add", ".")
    git("update-index", "--chmod=+x", "docker/entrypoint.sh")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "files")
    return tmp_path


@needs_git
def test_a_crlf_entrypoint_in_the_upload_is_caught(tmp_path):
    repo = copy_repo(tmp_path)
    entry = repo / "docker" / "entrypoint.sh"
    entry.write_bytes(entry.read_bytes().replace(b"\n", b"\r\n"))  # what a Windows checkout produced
    found = check_deploy_files.problems(repo)
    assert any("docker/entrypoint.sh: CRLF line endings in the working tree" in p for p in found)
    assert any("first line is b'#!/bin/sh\\r'" in p for p in found)


@needs_git
def test_missing_gitattributes_rule_and_exec_bit_are_caught(tmp_path):
    repo = copy_repo(tmp_path)
    (repo / ".gitattributes").write_text("# empty\n", encoding="utf-8")
    subprocess.run(["git", "update-index", "--chmod=-x", "docker/entrypoint.sh"], cwd=repo, check=True)
    found = check_deploy_files.problems(repo)
    assert any("does not keep it LF" in p for p in found)
    assert any("expected 100755" in p for p in found)


@needs_git
def test_a_release_before_the_hardening_is_checked_only_for_what_breaks_a_container(tmp_path):
    repo = copy_repo(tmp_path)
    (repo / ".gitattributes").unlink()
    assert check_deploy_files.problems(repo, legacy=True) == []      # e.g. rollback to 8afcef3
    entry = repo / "docker" / "entrypoint.sh"
    entry.write_bytes(entry.read_bytes().replace(b"\n", b"\r\n"))
    assert check_deploy_files.problems(repo, legacy=True)            # CR bytes still block it


@needs_git
def test_removing_the_dockerfile_safeguard_is_caught(tmp_path):
    repo = copy_repo(tmp_path)
    dockerfile = repo / "Dockerfile"
    dockerfile.write_text(dockerfile.read_text(encoding="utf-8").replace("sed -i 's/\\r$//'", "true"), encoding="utf-8")
    assert any("strips CR" in p for p in check_deploy_files.problems(repo))


SAFE = {"BUNYAN_AUTH": "guest", "BUNYAN_SESSION_SECRET": "s" * 40, "BA_MODE": "mock", "BUNYAN_QA": "on"}


def test_the_production_variables_pass():
    assert railway_deploy.variable_problems(SAFE) == []


@pytest.mark.parametrize("change,expected", [
    ({"BA_MODE": "llm"}, "BA_MODE"),
    ({"ANTHROPIC_API_KEY": "x"}, "ANTHROPIC_API_KEY"),
    ({"BUNYAN_LLM_ACCESS": "codes"}, "BUNYAN_LLM_ACCESS"),
    ({"BUNYAN_REPAIR": "llm"}, "BUNYAN_REPAIR"),
    ({"BUNYAN_TOTAL_LLM_BUDGET_USD": "5.00"}, "BUNYAN_TOTAL_LLM_BUDGET_USD"),
    ({"BUNYAN_SESSION_SECRET": "short"}, "BUNYAN_SESSION_SECRET"),
    ({"BUNYAN_AUTH": "required"}, "BUNYAN_AUTH"),
    ({"BUNYAN_QA": "off"}, "BUNYAN_QA"),
])
def test_paid_ai_or_a_missing_secret_blocks_the_deployment(change, expected):
    found = railway_deploy.variable_problems({**SAFE, **change})
    assert found and expected in found[0]
    assert not any(v in " ".join(found) for v in change.values() if len(v) > 5 and v != "codes")  # no values


def test_preview_must_stay_self_contained_and_sandboxed():
    policy = ("sandbox allow-scripts allow-forms allow-modals; default-src 'none'; script-src https://x 'sha256-a'; "
              "style-src https://x 'sha256-b'; img-src https://x data:; base-uri 'none'; form-action 'none'")
    good = "<html><style>p{}</style><script>init()</script></html>"
    assert railway_deploy.preview_problems({"content-security-policy": policy}, good) == []
    assert railway_deploy.preview_problems({"content-security-policy": policy}, '<script src="app.js"></script>')
    assert railway_deploy.preview_problems({"content-security-policy": policy.replace("sandbox ", "")}, good)
    assert railway_deploy.preview_problems({"content-security-policy": policy + " 'unsafe-inline'"}, good)


def test_rollback_target_is_read_from_the_release_log():
    text = (REPO / "docs" / "deploy" / "RELEASES.md").read_text(encoding="utf-8")
    good = railway_deploy.last_known_good(text)
    assert good and len(good) == 40
    shallow = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=REPO,
                             capture_output=True, text=True).stdout.strip() == "true"
    if not shallow:  # CI checks out one commit only; with the full history the commit must exist
        assert subprocess.run(["git", "cat-file", "-e", f"{good}^{{commit}}"], cwd=REPO).returncode == 0
