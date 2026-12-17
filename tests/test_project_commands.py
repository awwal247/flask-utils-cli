import json
import os
import subprocess
import sys

import pytest
from click.testing import CliRunner

from flask_utils_cli import cli as cli_module
from flask_utils_cli.cli import main
from flask_utils_cli.logs import LevelFilter, follow, tail_logs
from flask_utils_cli.project import MARKER, find_project_root


def invoke(*args):
    return CliRunner().invoke(main, list(args))


@pytest.fixture()
def project(tmp_path, monkeypatch):
    """A freshly generated project; cwd is its root."""
    result = invoke("startproject", "site", "-d", str(tmp_path))
    assert result.exit_code == 0, result.output
    root = tmp_path / "site"
    monkeypatch.chdir(root)
    return root


def registry(root):
    return json.loads((root / MARKER).read_text())["apps"]


# --- startproject -----------------------------------------------------------

def test_startproject_creates_layout(project):
    for name in ["config.py", "factory.py", "wsgi.py", "conftest.py", "pytest.ini",
                 "requirements.txt", ".gitignore", ".env.example", MARKER,
                 "tests/test_project.py", "logs/.gitkeep"]:
        assert (project / name).exists(), name
    assert registry(project) == []


def test_startproject_refuses_non_empty_dir_but_force_keeps_apps(tmp_path, project):
    assert invoke("startapp", "blog").exit_code == 0
    assert invoke("startproject", "site", "-d", str(tmp_path)).exit_code != 0
    assert invoke("startproject", "site", "-d", str(tmp_path), "--force").exit_code == 0
    assert registry(project) == ["blog"]


@pytest.mark.parametrize("bad", ["1site", "my site", "", "-x"])
def test_startproject_rejects_bad_names(tmp_path, bad):
    assert invoke("startproject", bad, "-d", str(tmp_path)).exit_code != 0


def test_generated_project_tests_pass(project):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=project,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr


# --- startapp / register / unregister / listapps -----------------------------

def test_startapp_in_project_registers_and_loads(project):
    result = invoke("startapp", "blog")
    assert result.exit_code == 0, result.output
    assert (project / "blog" / "routes.py").is_file()
    assert registry(project) == ["blog"]
    assert "Registered 'blog'" in result.output


def test_startapp_from_subdirectory_still_targets_project_root(project):
    sub = project / "logs"
    os.chdir(sub)
    assert invoke("startapp", "shop").exit_code == 0
    assert (project / "shop").is_dir() and registry(project) == ["shop"]


def test_startapp_no_register(project):
    assert invoke("startapp", "blog", "--no-register").exit_code == 0
    assert registry(project) == []


@pytest.mark.parametrize("reserved", ["config", "factory", "tests", "logs"])
def test_startapp_rejects_reserved_names_in_project(project, reserved):
    result = invoke("startapp", reserved)
    assert result.exit_code != 0
    assert "reserved" in result.output
    assert not (project / reserved / "routes.py").exists()


def test_startapp_outside_project_keeps_old_behaviour(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = invoke("startapp", "blog")
    assert result.exit_code == 0
    assert "from blog import bp" in result.output
    assert not (tmp_path / MARKER).exists()


def test_unregister_then_register_roundtrip(project):
    invoke("startapp", "blog")
    result = invoke("unregister", "blog")
    assert result.exit_code == 0 and registry(project) == []
    assert (project / "blog").is_dir()  # files are never deleted
    assert invoke("unregister", "blog").exit_code != 0
    assert invoke("register", "blog").exit_code == 0
    assert registry(project) == ["blog"]
    assert "already registered" in invoke("register", "blog").output


def test_register_requires_existing_package(project):
    assert invoke("register", "ghost").exit_code != 0


def test_listapps(project):
    assert "No apps registered" in invoke("listapps").output
    invoke("startapp", "blog")
    invoke("startapp", "seo")
    out = invoke("listapps").output
    assert "blog" in out and "seo" in out
    (project / "seo" / "__init__.py").unlink()
    assert "missing folder" in invoke("listapps").output


def test_commands_outside_project_fail_cleanly(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for command in (["listapps"], ["check"], ["logs"], ["test"], ["unregister", "x"], ["run"]):
        result = invoke(*command)
        assert result.exit_code != 0, command
        assert "Not inside a flask-utils project" in result.output


def test_invalid_registry_is_reported(project):
    (project / MARKER).write_text("{nope")
    result = invoke("listapps")
    assert result.exit_code != 0 and "not valid JSON" in result.output


def test_registry_discovery_walks_up(project):
    assert find_project_root(project / "logs") == project.resolve()


# --- test -------------------------------------------------------------------

def test_test_runs_project_and_every_app(project):
    invoke("startapp", "blog")
    invoke("startapp", "seo")
    result = invoke("test")
    assert result.exit_code == 0, result.output
    assert "All test suites passed (3)" in result.output


def test_test_single_app_and_pytest_args(project, monkeypatch):
    invoke("startapp", "seo")
    calls = []
    monkeypatch.setattr(cli_module, "_pytest", lambda cwd, args: calls.append((cwd, args)) or 0)
    assert invoke("test", "seo", "-k", "index", "-x").exit_code == 0
    assert calls == [(project / "seo", ["tests", "-k", "index", "-x"])]


def test_test_unknown_app_is_an_error(project):
    invoke("startapp", "blog")
    result = invoke("test", "nothere")
    assert result.exit_code != 0 and "not a registered app" in result.output


def test_test_reports_failures_with_exit_code(project):
    invoke("startapp", "blog")
    (project / "blog" / "tests" / "test_blog.py").write_text("def test_fail():\n    assert False\n")
    result = invoke("test")
    assert result.exit_code == 1
    assert "FAILED: blog" in result.output


# --- check ------------------------------------------------------------------

def test_check_clean_project(project):
    invoke("startapp", "blog")
    result = invoke("check")
    assert result.exit_code == 0, result.output
    assert "0 error(s), 0 warning(s)" in result.output


def test_check_flags_missing_app_folder_and_unregistered_app(project):
    invoke("startapp", "blog")
    invoke("startapp", "seo", "--no-register")
    (project / "blog" / "__init__.py").unlink()
    result = invoke("check")
    assert result.exit_code == 1
    assert "app 'blog' has no __init__.py" in result.output
    assert "'seo' looks like an app but is not registered" in result.output


def test_check_flags_missing_required_file(project):
    (project / "factory.py").unlink()
    result = invoke("check")
    assert result.exit_code == 1 and "factory.py is missing" in result.output


def test_check_detects_duplicate_url_rules(project):
    invoke("startapp", "blog")
    invoke("startapp", "news")
    routes = (project / "news" / "routes.py").read_text().replace('url_prefix="/news"', 'url_prefix="/blog"')
    (project / "news" / "routes.py").write_text(routes)
    result = invoke("check")
    assert result.exit_code == 1 and "is claimed by" in result.output


def test_check_flags_duplicate_registry_entries(project):
    invoke("startapp", "blog")
    data = json.loads((project / MARKER).read_text())
    data["apps"].append("blog")
    (project / MARKER).write_text(json.dumps(data))
    result = invoke("check")
    assert result.exit_code == 1 and "registered more than once" in result.output


# --- run --------------------------------------------------------------------

def test_run_invokes_flask_with_project_wsgi(project, monkeypatch):
    seen = {}

    def fake_call(command, cwd, env):
        seen.update(command=command, cwd=cwd, env=env)
        return 0

    monkeypatch.setattr(cli_module.subprocess, "call", fake_call)
    result = invoke("run", "--port", "8001", "--no-debug")
    assert result.exit_code == 0
    assert seen["cwd"] == project.resolve()
    assert seen["command"][-4:] == ["--host", "127.0.0.1", "--port", "8001"]
    assert "wsgi" in seen["command"] and seen["env"]["FLASK_DEBUG"] == "0"


def test_run_propagates_server_exit_code(project, monkeypatch):
    monkeypatch.setattr(cli_module.subprocess, "call", lambda *a, **k: 3)
    assert invoke("run").exit_code == 3


# --- logs -------------------------------------------------------------------

LOG = (
    "2026-01-01 10:00:00,000 INFO [factory] started\n"
    "2026-01-01 10:00:01,000 WARNING [factory] slow\n"
    "2026-01-01 10:00:02,000 ERROR [factory] boom\n"
    "Traceback (most recent call last):\n"
    "  ValueError: x\n"
    "2026-01-01 10:00:03,000 INFO [factory] recovered\n"
)


def test_logs_missing_file_is_friendly(project):
    result = invoke("logs")
    assert result.exit_code == 0 and "No log file yet" in result.output


def test_logs_tail_and_level_filter(project):
    (project / "logs" / "app.log").write_text(LOG)
    assert "started" in invoke("logs").output
    last = invoke("logs", "-n", "1").output
    assert "recovered" in last and "started" not in last
    errors = invoke("logs", "--level", "error").output
    assert "boom" in errors and "ValueError: x" in errors  # traceback stays with its header
    assert "started" not in errors and "recovered" not in errors


def test_follow_yields_new_complete_lines_and_survives_rotation(tmp_path):
    path = tmp_path / "app.log"
    path.write_text("2026-01-01 10:00:00,000 INFO [a] one\n")
    flt = LevelFilter()
    _, offset = tail_logs(path, 10, flt)
    def append(text):
        def step():
            with path.open("a") as fh:
                fh.write(text)
        return step

    steps = iter([
        append("2026-01-01 10:00:01,000 INFO [a] two\n2026-01-01 10:00:02,0"),
        append("00 INFO [a] three\n"),  # completes the partial line
        lambda: path.write_text("2026-01-01 10:00:03,000 INFO [a] four\n"),  # rotated/truncated
    ])
    state = {"n": 0}

    def sleep(_):
        state["n"] += 1
        step = next(steps, None)
        if step:
            step()

    out = list(follow(path, flt, offset=offset, sleep=sleep, should_stop=lambda: state["n"] >= 4))
    assert [line.split("] ")[1] for line in out] == ["two", "three", "four"]


def test_dev_server_console_output_survives_file_logging(project):
    """werkzeug must keep a console handler, and the log file must stay free of colour codes."""
    code = (
        "import logging\n"
        "from factory import create_app\n"
        "create_app('development')\n"
        "w = logging.getLogger('werkzeug')\n"
        "print(any(type(h) is logging.StreamHandler for h in w.handlers))\n"
        "w.info('\\x1b[31mcoloured\\x1b[0m')\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=project, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines()[0] == "True"
    log = (project / "logs" / "app.log").read_text()
    assert "coloured" in log and "\x1b" not in log
