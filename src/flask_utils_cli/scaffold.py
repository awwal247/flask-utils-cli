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
  <meta name="theme-color" content="#101827">
  <title>{name} is ready | Flask Utils CLI</title>
  <style>
    :root {{ color-scheme: dark; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; overflow: hidden; color: #f8fafc; background: radial-gradient(ellipse at 50% 0%, #263b5c 0%, #101827 55%, #080d17 100%); }}
    main {{ position: relative; z-index: 1; width: min(92vw, 680px); padding: 3.5rem 2rem; text-align: center; }}
    .badge {{ display: inline-flex; align-items: center; gap: .5rem; padding: .5rem .85rem; border: 1px solid #285c4b; border-radius: 999px; color: #9ae6c4; background: #12382d80; font-size: .85rem; font-weight: 650; letter-spacing: .02em; }}
    .check {{ display: inline-grid; place-items: center; width: 1.25rem; height: 1.25rem; border-radius: 50%; color: #09251b; background: #86efac; font-size: .85rem; }}
    h1 {{ margin: 1.5rem 0 .8rem; font-size: clamp(2.5rem, 8vw, 4.7rem); line-height: 1.04; letter-spacing: -.055em; }}
    h1 span {{ color: #8bafff; }}
    .lead {{ max-width: 490px; margin: 0 auto; color: #bac6d8; font-size: clamp(1rem, 2.5vw, 1.15rem); line-height: 1.75; }}
    .learn {{ margin-top: 2rem; padding: 1rem 1.5rem; border: 0; border-radius: 12px; color: #101827; background: #a8c5ff; font: inherit; font-weight: 750; text-decoration: none; display: inline-flex; align-items: center; justify-content: center; transition: transform .2s ease, background .2s ease; }}
    .learn:hover {{ transform: translateY(-2px); background: #c3d6ff; }}
    .learn:focus-visible {{ outline: 3px solid #fff; outline-offset: 4px; }}
    .hint {{ margin-top: 1.25rem; color: #8292aa; font-size: .88rem; }}
    #confetti {{ position: fixed; inset: 0; z-index: 0; width: 100%; height: 100%; pointer-events: none; }}
    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ scroll-behavior: auto !important; transition: none !important; }} }}
  </style>
</head>
<body>
  <canvas id="confetti" aria-hidden="true"></canvas>
  <main>
    <div class="badge"><span class="check" aria-hidden="true">✓</span> Flask app running successfully</div>
    <h1><span>{name}</span> is ready.</h1>
    <p class="lead">Your Flask application is up and running. Your next great idea can start here.</p>
    <p class="hint">New to Flask? Learn how it works.</p>
    <a class="learn" href="https://flask.palletsprojects.com/en/stable/tutorial/" target="_blank" rel="noopener noreferrer">Learn Flask <span aria-hidden="true">&nbsp;↗</span></a>
  </main>
  <script>
    (() => {{
      const canvas = document.getElementById("confetti");
      const ctx = canvas.getContext("2d");
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (reduceMotion || !ctx) return;
      let width = 0, height = 0, particles = [];
      const colors = ["#8bafff", "#86efac", "#fcd34d", "#f9a8d4", "#c4b5fd", "#67e8f9"];
      const resize = () => {{ width = canvas.width = window.innerWidth * devicePixelRatio; height = canvas.height = window.innerHeight * devicePixelRatio; ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0); }};
      const burst = () => {{
        const count = Math.min(150, Math.max(70, Math.floor(window.innerWidth / 7)));
        for (let i = 0; i < count; i++) {{
          const angle = Math.random() * Math.PI * 2;
          const speed = 3 + Math.random() * 8;
          particles.push({{ x: window.innerWidth * (.15 + Math.random() * .7), y: window.innerHeight + 12, vx: Math.cos(angle) * speed, vy: -Math.abs(Math.sin(angle) * speed) - 5 - Math.random() * 7, gravity: .13 + Math.random() * .08, size: 4 + Math.random() * 5, rotation: Math.random() * 6, spin: (Math.random() - .5) * .22, color: colors[Math.floor(Math.random() * colors.length)], life: 100 + Math.random() * 65 }});
        }}
      }};
      const frame = () => {{
        ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);
        particles = particles.filter(p => p.life-- > 0 && p.y < window.innerHeight + 30);
        for (const p of particles) {{ p.vy += p.gravity; p.x += p.vx; p.y += p.vy; p.rotation += p.spin; ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rotation); ctx.fillStyle = p.color; ctx.globalAlpha = Math.min(1, p.life / 25); ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * .65); ctx.restore(); }}
        if (particles.length) requestAnimationFrame(frame);
      }};
      resize(); window.addEventListener("resize", resize, {{ passive: true }}); burst(); requestAnimationFrame(frame);
    }})();
  </script>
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
