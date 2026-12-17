"""Generate the files for a new Flask app package."""
from __future__ import annotations

import keyword
import re
from pathlib import Path

NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")

INIT_TEMPLATE = '''"""{name} Flask application package."""
from .routes import bp

__all__ = ["bp"]
'''

APP_TEMPLATE = '''"""Development entry point for the {name} app."""
from flask import Flask

try:  # Package import (for example, ``python -m`` or tests).
    from .routes import bp
except ImportError:  # Flask auto-discovers app.py when run inside this folder.
    from routes import bp


def create_app():
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app


app = create_app()
'''

ROUTES_TEMPLATE = '''from flask import Blueprint, render_template

bp = Blueprint(
    "{name}",
    __name__,
    url_prefix="/{name}",
    template_folder="templates",
)


@bp.get("/")
def index():
    return render_template("{name}/index.html")
'''

INDEX_TEMPLATE = '''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f3eee3">
  <meta name="description" content="{name} is running. This Flask app was created with flask-utils-cli.">
  <title>{name} is ready | Flask Utils CLI</title>
  <style>
    :root {{
      color-scheme: light;
      --paper: #f3eee3;
      --ink: #171615;
      --muted: #777166;
      --orange: #ff4b1f;
      --green: #8bd69a;
      font-family: Inter, Arial, Helvetica, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      padding: clamp(2rem, 7vw, 5.5rem) 1.25rem;
      color: var(--ink);
      background: var(--paper);
    }}
    main {{ width: min(100%, 760px); margin: 0 auto; }}
    .eyebrow {{
      display: inline-block;
      margin: 0 0 2.2rem;
      padding: .55rem .85rem;
      color: var(--paper);
      background: var(--ink);
      font: 700 .82rem/1.2 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      letter-spacing: .09em;
      text-transform: uppercase;
    }}
    h1 {{
      max-width: 720px;
      margin: 0 0 1.2rem;
      font-size: clamp(3.1rem, 10vw, 6.4rem);
      line-height: .94;
      letter-spacing: -.075em;
      font-weight: 900;
    }}
    h1 .highlight {{
      display: inline-block;
      margin-top: .08em;
      padding: .02em .13em .08em;
      background: var(--orange);
      box-decoration-break: clone;
      -webkit-box-decoration-break: clone;
    }}
    .intro {{
      max-width: 590px;
      margin: 0 0 2rem;
      color: #514d46;
      font-size: clamp(1rem, 2.4vw, 1.18rem);
      line-height: 1.7;
    }}
    .terminal {{
      position: relative;
      margin: 2rem 0 2.1rem;
      padding: 2.3rem clamp(1.1rem, 4vw, 2rem) 1.8rem;
      color: #f4f0e8;
      background: #151515;
      box-shadow: 12px 12px 0 var(--orange);
      overflow-wrap: anywhere;
    }}
    .dots {{ display: flex; gap: .45rem; margin: 0 0 1.45rem; }}
    .dots i {{ width: .72rem; height: .72rem; border-radius: 50%; background: #514d46; }}
    .terminal p {{
      margin: .65rem 0;
      font: 500 clamp(.88rem, 2.7vw, 1.08rem)/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }}
    .prompt {{ color: var(--orange); font-weight: 800; }}
    .success {{ color: var(--green); }}
    .action {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 3.7rem;
      margin: .25rem 0 1.1rem;
      padding: .85rem 1.35rem;
      border: 3px solid var(--ink);
      color: var(--ink);
      background: var(--orange);
      box-shadow: 7px 7px 0 var(--ink);
      font: 800 1rem/1.2 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      text-decoration: none;
      transition: transform .15s ease, box-shadow .15s ease;
    }}
    .action:hover {{ transform: translate(3px, 3px); box-shadow: 4px 4px 0 var(--ink); }}
    .action:focus-visible {{ outline: 3px solid var(--ink); outline-offset: 5px; }}
    .docs {{ display: block; width: fit-content; color: var(--muted); font: 700 .95rem/1.5 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; text-underline-offset: 4px; }}
    footer {{ margin-top: 3.2rem; font: 700 .85rem/1.6 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    footer span {{ color: var(--muted); font-weight: 500; }}
    @media (max-width: 480px) {{
      body {{ padding-top: 2.5rem; }}
      .eyebrow {{ margin-bottom: 1.7rem; font-size: .72rem; }}
      .terminal {{ padding-top: 1.6rem; }}
      .action {{ width: calc(100% - 7px); font-size: .88rem; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition: none !important; }} }}
  </style>
</head>
<body>
  <main>
    <p class="eyebrow">Flask Utils CLI / App created</p>
    <h1>{name} is <span class="highlight">ready.</span></h1>
    <p class="intro">Your Flask application is running successfully. The starter page is in place — now make it yours.</p>
    <section class="terminal" aria-label="Application status">
      <div class="dots" aria-hidden="true"><i></i><i></i><i></i></div>
      <p><span class="prompt">$</span> flask-utils startapp {name}</p>
      <p><span class="prompt">$</span> open /{name}/</p>
      <p class="success">✓ Flask app running successfully</p>
    </section>
    <a class="action" href="https://flask.palletsprojects.com/en/stable/tutorial/">READ THE FLASK TUTORIAL&nbsp; ↗</a>
    <a class="docs" href="https://flask.palletsprojects.com/en/stable/" target="_blank" rel="noopener noreferrer">flask.palletsprojects.com</a>
    <footer>BUILT WITH FLASK-UTILS-CLI<br><span>A clean starting point for your next project.</span></footer>
  </main>
</body>
</html>
'''

TEST_TEMPLATE = '''import pytest

from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_index(client):
    response = client.get("/{name}/")
    assert response.status_code == 200
    assert b"Flask app running successfully" in response.data
'''


class ScaffoldError(Exception):
    """Raised for invalid input or an existing target."""


def validate_name(name: str) -> str:
    if not NAME_RE.match(name) or keyword.iskeyword(name):
        raise ScaffoldError(
            f"'{name}' is not a valid app name: use letters, digits and underscores, "
            "starting with a letter or underscore, and avoid Python keywords."
        )
    if name.isupper() or any(c.isupper() for c in name):
        raise ScaffoldError(
            f"'{name}' must be lowercase (e.g. '{name.lower()}')."
        )
    return name


def write_app(name: str, destination: Path, force: bool = False) -> list[Path]:
    """Create the app package under destination/ and return the files written."""
    validate_name(name)
    app_dir = destination / name
    if app_dir.exists() and not force:
        raise ScaffoldError(
            f"Destination '{app_dir}' already exists. Use --force to overwrite."
        )

    files = {
        app_dir / "__init__.py": INIT_TEMPLATE.format(name=name),
        app_dir / "app.py": APP_TEMPLATE.format(name=name),
        app_dir / "routes.py": ROUTES_TEMPLATE.format(name=name),
        app_dir / "templates" / name / "index.html": INDEX_TEMPLATE.format(name=name),
        app_dir / "tests" / f"test_{name}.py": TEST_TEMPLATE.format(name=name),
    }

    written: list[Path] = []
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return written
