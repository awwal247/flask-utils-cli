from pathlib import Path
import re

from click.testing import CliRunner

from flask_utils_cli import __version__
from flask_utils_cli.cli import main


ROOT = Path(__file__).resolve().parents[1]


def test_release_version_is_consistent():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert __version__ == "0.2.1"
    assert re.search(r'^version\s*=\s*"0\.2\.1"$', pyproject, re.MULTILINE)


def test_author_metadata_is_dev_awwal():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'authors = [{ name = "Dev Awwal" }]' in pyproject


def test_pytest_is_installed_as_runtime_dependency():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    dependencies = re.search(r'^dependencies\s*=\s*\[(.*?)\]$', pyproject, re.MULTILINE)
    assert dependencies is not None
    assert '"pytest>=7.0"' in dependencies.group(1)


def test_primary_cli_help_works_without_a_flask_project():
    result = CliRunner().invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "startproject" in result.output
    assert "startapp" in result.output
