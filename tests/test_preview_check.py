"""The preview rendering check is reported next to the 8 functional checks, never folded into them.

No Node.js needed: the check itself is replaced here; tests/test_preview_browser.py and
tests/test_qa_pipeline.py run it for real in Chromium.
"""

import json

from backend.agents.qa_tester import runner as qa_tester_runner
from backend.orchestrator import preview_check, run_pipeline
from test_qa_pipeline import Recorder, StandInRunner, load_requirements, make_project


def run(tmp_path, checker):
    project = run_pipeline(make_project(load_requirements("task_manager_en")), tmp_path, Recorder(),
                           qa_runner=StandInRunner(), preview_checker=checker)
    return project


def test_functional_pass_with_a_failed_preview_is_not_reported_as_verified(tmp_path):
    def blank_preview(app_dir, workdir):
        return {"status": "failed", "problems": ["title_visible: app title is \"\""]}

    project = run(tmp_path, blank_preview)
    assert project["status"] == "completed"
    assert project["qa"]["status"] == "passed"          # the 8 functional checks, unchanged
    assert project["qa"]["preview"] == {"status": "failed", "problems": ['title_visible: app title is ""']}


def test_verified_preview_is_recorded(tmp_path):
    calls = []

    def ok(app_dir, workdir):
        calls.append((app_dir, workdir))
        return {"status": "verified", "problems": []}

    project = run(tmp_path, ok)
    assert project["qa"]["preview"]["status"] == "verified"
    assert calls == [(tmp_path / "app", tmp_path)]  # the generated app, as stored


def test_a_crashing_check_is_unavailable_not_verified(tmp_path):
    def crash(app_dir, workdir):
        raise RuntimeError("boom")

    project = run(tmp_path, crash)
    assert project["status"] == "completed" and project["qa"]["preview"]["status"] == "unavailable"


def test_no_preview_check_without_real_qa(tmp_path):
    """Injected stand-in QA (as in most tests) does not start the browser check by itself."""
    project = run_pipeline(make_project(load_requirements("task_manager_en")), tmp_path, Recorder(),
                           qa_runner=StandInRunner())
    assert "preview" not in project["qa"]


def test_the_real_qa_brings_the_preview_check(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(preview_check, "check_preview", lambda a, w: seen.append(a) or {"status": "verified"})
    monkeypatch.setattr(qa_tester_runner, "run_qa", StandInRunner())  # Sara's runner, without a browser
    project = run_pipeline(make_project(load_requirements("task_manager_en")), tmp_path, Recorder(),
                           qa_runner=qa_tester_runner.run_qa)
    assert seen and project["qa"]["preview"]["status"] == "verified"


def test_a_page_that_cannot_be_combined_fails_without_a_browser(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    (app / "index.html").write_text("<!doctype html><p>no links</p>", encoding="utf-8")
    (app / "style.css").write_text("p{}", encoding="utf-8")
    (app / "app.js").write_text("", encoding="utf-8")
    result = preview_check.check_preview(app, tmp_path)
    assert result["status"] == "failed" and "could not be built" in result["problems"][0]
    assert json.loads((tmp_path / "preview_check.json").read_text(encoding="utf-8"))["status"] == "failed"


def test_without_node_the_check_is_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(preview_check.shutil, "which", lambda name: None)
    app = tmp_path / "app"
    app.mkdir()
    (app / "index.html").write_text('<link rel="stylesheet" href="style.css"><script src="app.js"></script>',
                                    encoding="utf-8")
    (app / "style.css").write_text("p{}", encoding="utf-8")
    (app / "app.js").write_text("", encoding="utf-8")
    assert preview_check.check_preview(app, tmp_path)["status"] == "unavailable"
