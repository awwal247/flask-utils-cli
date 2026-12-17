"""Project discovery and the app registry stored in ``flask_utils.json``."""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

MARKER = "flask_utils.json"

# Names an app may not use inside a project: they would shadow project modules.
RESERVED_NAMES = frozenset(
    {"config", "factory", "wsgi", "tests", "conftest", "logs", "app", "flask"}
)


class ProjectError(Exception):
    """Raised when the project layout or registry is missing or invalid."""


def find_project_root(start: Optional[Path] = None) -> Optional[Path]:
    """Walk upwards from ``start`` (default: cwd) looking for ``flask_utils.json``."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / MARKER).is_file():
            return candidate
    return None


def require_project_root(start: Optional[Path] = None) -> Path:
    root = find_project_root(start)
    if root is None:
        raise ProjectError(
            f"Not inside a flask-utils project ({MARKER} not found). "
            "Create one with: flask-utils startproject NAME"
        )
    return root


@dataclass
class Project:
    root: Path
    name: str
    apps: List[str] = field(default_factory=list)

    @property
    def registry_path(self) -> Path:
        return self.root / MARKER

    @property
    def log_path(self) -> Path:
        return self.root / "logs" / "app.log"

    def app_dir(self, app: str) -> Path:
        return self.root / app

    @classmethod
    def load(cls, root: Path) -> "Project":
        path = root / MARKER
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ProjectError(f"{MARKER} not found in {root}.") from exc
        except json.JSONDecodeError as exc:
            raise ProjectError(f"{MARKER} is not valid JSON: {exc}") from exc
        apps = data.get("apps", []) if isinstance(data, dict) else None
        if not isinstance(apps, list) or not all(isinstance(a, str) for a in apps):
            raise ProjectError(f'{MARKER} must contain {{"apps": ["name", ...]}}.')
        return cls(root=root, name=str(data.get("project") or root.name), apps=apps)

    def save(self) -> None:
        """Write the registry atomically so a crash never leaves a half-written file."""
        payload = json.dumps({"project": self.name, "apps": self.apps}, indent=2) + "\n"
        fd, tmp = tempfile.mkstemp(dir=self.root, prefix=".flask_utils-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp, self.registry_path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    def register(self, app: str) -> bool:
        """Add ``app``; return False if it was already registered."""
        if app in self.apps:
            return False
        self.apps.append(app)
        self.save()
        return True

    def unregister(self, app: str) -> bool:
        """Remove ``app``; return False if it was not registered."""
        if app not in self.apps:
            return False
        self.apps.remove(app)
        self.save()
        return True
