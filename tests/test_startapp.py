import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from flask_utils_cli.cli import main, startapp
from flask_utils_cli.scaffold import ScaffoldError, write_app


def test_startapp_creates_files(tmp_path):
    result = CliRunner().invoke(startapp, ["blog", "-d", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "blog" / "__init__.py").is_file()
    assert (tmp_path / "blog" / "app.py").is_file()
    assert (tmp_path / "blog" / "routes.py").is_file()
    assert (tmp_path / "blog" / "templates" / "blog" / "index.html").is_file()
    assert (tmp_path / "blog" / "tests" / "test_blog.py").is_file()
    assert "from blog import bp" in result.output


def test_generated_app_responds(tmp_path):
    write_app("shop", tmp_path)
    sys.path.insert(0, str(tmp_path))
    try:
        from flask import Flask
        from shop import bp

        app = Flask(__name__)
        app.register_blueprint(bp)
        response = app.test_client().get("/shop/")
        assert response.status_code == 200
        assert b"shop" in response.data
    finally:
        sys.path.remove(str(tmp_path))
        sys.modules.pop("shop", None)
        sys.modules.pop("shop.routes", None)


def test_generated_app_is_runnable_from_its_directory(tmp_path):
    write_app("portal", tmp_path)
    sys.path.insert(0, str(tmp_path / "portal"))
    try:
        from app import app

        response = app.test_client().get("/portal/")
        assert response.status_code == 200
        assert b"Flask app running successfully" in response.data
        assert b"Flask Utils CLI / App created" in response.data
        assert b"--paper: #f3eee3" in response.data
        assert b"--orange: #ff4b1f" in response.data
        assert b"confetti" not in response.data
        assert b"READ THE FLASK TUTORIAL" in response.data
        assert b"https://flask.palletsprojects.com/en/stable/tutorial/" in response.data
    finally:
        sys.path.remove(str(tmp_path / "portal"))
        sys.modules.pop("app", None)
        sys.modules.pop("routes", None)


def test_existing_directory_refused_without_force(tmp_path):
    (tmp_path / "blog").mkdir()
    with pytest.raises(ScaffoldError):
        write_app("blog", tmp_path)
    write_app("blog", tmp_path, force=True)


@pytest.mark.parametrize("bad", ["1app", "my-app", "class", "Blog"])
def test_invalid_names_rejected(tmp_path, bad):
    with pytest.raises(ScaffoldError):
        write_app(bad, tmp_path)


def test_generated_test_passes(tmp_path):
    write_app("notes", tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests"],
        cwd=tmp_path / "notes", capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_main_group_lists_startapp():
    result = CliRunner().invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "startapp" in result.output


def test_generated_success_page_contains_expected_content(tmp_path):
    write_app("landing", tmp_path)
    html = (tmp_path / "landing" / "templates" / "landing" / "index.html").read_text(encoding="utf-8")
    assert "Flask app running successfully" in html
    assert "Flask Utils CLI / App created" in html
    assert "--paper: #f3eee3" in html
    assert "--orange: #ff4b1f" in html
    assert "READ THE FLASK TUTORIAL" in html
    assert "confetti" not in html
    assert "https://flask.palletsprojects.com/en/stable/tutorial/" in html
