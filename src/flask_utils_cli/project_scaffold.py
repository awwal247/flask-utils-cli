"""Generate the files for a new Flask project (``flask-utils startproject``)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List

from .project import MARKER, Project, ProjectError
from .scaffold import ScaffoldError

PROJECT_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")

# Templates use the literal token __PROJECT__ so braces need no escaping.

CONFIG_TEMPLATE = '''"""Settings per environment. Choose one with APP_ENV (development, testing, production)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    LOG_DIR = BASE_DIR / "logs"
    LOG_FILE = "app.log"
    # Set LOG_TO_FILE=0 on read-only hosts (for example serverless platforms).
    LOG_TO_FILE = os.environ.get("LOG_TO_FILE", "1") == "1"
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")


class DevelopmentConfig(Config):
    DEBUG = True
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG")


class TestingConfig(Config):
    TESTING = True
    LOG_TO_FILE = False


class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.environ.get("SECRET_KEY")  # required: create_app() refuses to start without it


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
'''

FACTORY_TEMPLATE = '''"""Application factory: loads config, sets up logging and registers every installed app."""
import importlib
import json
import logging
import os
import re
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, jsonify

from config import CONFIGS

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
_ANSI = re.compile(r"\\x1b\\[[0-9;]*m")


class PlainFormatter(logging.Formatter):
    """Keep colour codes (used by the dev server) out of the log file."""

    def format(self, record):
        return _ANSI.sub("", super().format(record))


def installed_apps():
    """Apps listed in flask_utils.json (managed by startapp / register / unregister)."""
    registry = json.loads((BASE_DIR / "flask_utils.json").read_text(encoding="utf-8"))
    return list(registry.get("apps", []))


def configure_logging(app):
    level = getattr(logging, str(app.config["LOG_LEVEL"]).upper(), logging.INFO)
    loggers = (app.logger, logging.getLogger("werkzeug"))
    for logger in loggers:  # create_app() may run many times (tests): never stack handlers
        logger.setLevel(level)
        for handler in [h for h in logger.handlers if getattr(h, "_flask_utils", False)]:
            logger.removeHandler(handler)
            handler.close()
    # Flask only prints "Running on ..." and request lines to the console when the
    # werkzeug logger has no handler of its own, so give it one explicitly.
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(message)s"))
    console._flask_utils = True
    logging.getLogger("werkzeug").addHandler(console)
    if not app.config["LOG_TO_FILE"]:
        return
    try:
        log_dir = Path(app.config["LOG_DIR"])
        log_dir.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_dir / app.config["LOG_FILE"], maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
    except OSError as exc:  # read-only filesystem, for example on serverless hosts
        app.logger.warning("File logging disabled: %s", exc)
        return
    handler.setFormatter(PlainFormatter(LOG_FORMAT))
    handler.setLevel(level)
    handler._flask_utils = True
    for logger in loggers:
        logger.addHandler(handler)


def create_app(config_name=None):
    config_name = config_name or os.environ.get("APP_ENV", "development")
    try:
        config_class = CONFIGS[config_name]
    except KeyError:
        raise RuntimeError(
            f"Unknown APP_ENV {config_name!r}; choose from: {', '.join(CONFIGS)}."
        ) from None

    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be set (see .env.example).")
    configure_logging(app)

    for name in installed_apps():
        try:
            module = importlib.import_module(name)
        except ImportError as exc:
            raise RuntimeError(f"Could not import registered app '{name}': {exc}") from exc
        blueprint = getattr(module, "bp", None)
        if blueprint is None:
            raise RuntimeError(f"App '{name}' does not expose a Blueprint called 'bp'.")
        app.register_blueprint(blueprint)
        app.logger.debug("Registered app '%s'", name)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    return app
'''

WSGI_TEMPLATE = '''"""WSGI entry point: ``flask --app wsgi run`` or ``gunicorn wsgi:app``."""
from factory import create_app

app = create_app()
'''

CONFTEST_TEMPLATE = '''"""Makes this folder the pytest root so ``factory`` and ``config`` are importable."""
'''

PYTEST_INI_TEMPLATE = '''[pytest]
testpaths = tests
'''

TEST_TEMPLATE = '''import pytest

from factory import create_app, installed_apps


@pytest.fixture()
def app():
    return create_app("testing")


def test_health(app):
    response = app.test_client().get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_registered_apps_are_loaded(app):
    for name in installed_apps():
        assert name in app.blueprints
'''

REQUIREMENTS_TEMPLATE = '''Flask>=2.3
python-dotenv>=1.0
'''

REQUIREMENTS_DEV_TEMPLATE = '''-r requirements.txt
pytest>=7.0
flask-utils-cli
'''

ENV_EXAMPLE_TEMPLATE = '''# Copy to .env (never commit it).
APP_ENV=development
SECRET_KEY=change-me
LOG_LEVEL=DEBUG
'''

GITIGNORE_TEMPLATE = '''__pycache__/
*.py[cod]
.venv/
venv/
.env
.pytest_cache/
logs/*.log*
'''

README_TEMPLATE = '''# __PROJECT__

A Flask project created with flask-utils-cli.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

## Everyday commands

```bash
flask-utils startapp blog     # create and register an app
flask-utils listapps          # show registered apps
flask-utils run               # development server
flask-utils test              # project tests, then each app's tests
flask-utils test blog         # one app's tests
flask-utils check             # validate project configuration
flask-utils logs -f           # follow logs/app.log
flask-utils unregister blog   # stop loading an app (files are kept)
```

Registered apps live in `flask_utils.json` and are loaded by `factory.create_app()`.
Set `APP_ENV=production` and `SECRET_KEY` in production. On read-only hosts set `LOG_TO_FILE=0`.
'''


def validate_project_name(name: str) -> str:
    if not PROJECT_NAME_RE.match(name):
        raise ScaffoldError(
            f"'{name}' is not a valid project name: start with a letter and use only "
            "letters, digits, '-' and '_'."
        )
    return name


def write_project(name: str, destination: Path, force: bool = False) -> List[Path]:
    """Create destination/name as a new project and return the files written."""
    validate_project_name(name)
    root = destination / name
    if root.exists() and any(root.iterdir()) and not force:
        raise ScaffoldError(f"Destination '{root}' already exists and is not empty. Use --force to overwrite.")

    files = {
        "config.py": CONFIG_TEMPLATE,
        "factory.py": FACTORY_TEMPLATE,
        "wsgi.py": WSGI_TEMPLATE,
        "conftest.py": CONFTEST_TEMPLATE,
        "pytest.ini": PYTEST_INI_TEMPLATE,
        "requirements.txt": REQUIREMENTS_TEMPLATE,
        "requirements-dev.txt": REQUIREMENTS_DEV_TEMPLATE,
        ".env.example": ENV_EXAMPLE_TEMPLATE,
        ".gitignore": GITIGNORE_TEMPLATE,
        "README.md": README_TEMPLATE.replace("__PROJECT__", name),
        "tests/test_project.py": TEST_TEMPLATE,
        "logs/.gitkeep": "",
    }

    existing_apps: List[str] = []
    if (root / MARKER).is_file():  # --force must never forget registered apps
        try:
            existing_apps = Project.load(root).apps
        except ProjectError:
            pass

    root.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)

    project = Project(root=root, name=name, apps=existing_apps)
    project.save()
    written.append(project.registry_path)
    return written
