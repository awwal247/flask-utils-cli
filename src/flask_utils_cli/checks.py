"""Project configuration checks used by ``flask-utils check``."""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from typing import List

from .project import MARKER, RESERVED_NAMES, Project
from .scaffold import ScaffoldError, validate_name

ERROR, WARNING, OK = "error", "warning", "ok"

REQUIRED_FILES = ("config.py", "factory.py", "wsgi.py")
RECOMMENDED_FILES = ("requirements.txt",)

# Build the app in a clean interpreter and report URL rules claimed twice.
_PROBE = """
import json, collections
from factory import create_app
app = create_app("testing")
seen = collections.defaultdict(list)
for rule in app.url_map.iter_rules():
    if rule.endpoint == "static":
        continue
    for method in rule.methods - {"HEAD", "OPTIONS"}:
        seen[rule.rule + " [" + method + "]"].append(rule.endpoint)
dupes = {k: v for k, v in seen.items() if len(v) > 1}
print(json.dumps({"blueprints": sorted(app.blueprints), "duplicates": dupes}))
"""


@dataclass
class Finding:
    level: str
    message: str


def run_checks(project: Project) -> List[Finding]:
    findings: List[Finding] = []
    root = project.root

    for name in REQUIRED_FILES:
        if (root / name).is_file():
            findings.append(Finding(OK, f"{name} found"))
        else:
            findings.append(Finding(ERROR, f"{name} is missing from the project root"))
    for name in RECOMMENDED_FILES:
        if not (root / name).is_file():
            findings.append(Finding(WARNING, f"{name} is missing"))

    seen = set()
    for app in project.apps:
        if app in seen:
            findings.append(Finding(ERROR, f"'{app}' is registered more than once in {MARKER}"))
            continue
        seen.add(app)
        try:
            validate_name(app)
        except ScaffoldError as exc:
            findings.append(Finding(ERROR, f"registered app: {exc}"))
            continue
        if app in RESERVED_NAMES:
            findings.append(Finding(ERROR, f"'{app}' is a reserved name and shadows a project module"))
            continue
        app_dir = project.app_dir(app)
        if not app_dir.is_dir():
            findings.append(Finding(ERROR, f"app '{app}' is registered but its folder is missing"))
        elif not (app_dir / "__init__.py").is_file():
            findings.append(Finding(ERROR, f"app '{app}' has no __init__.py"))
        else:
            findings.append(Finding(OK, f"app '{app}' found"))

    for child in sorted(root.iterdir()):
        if (
            child.is_dir()
            and not child.name.startswith((".", "_"))
            and child.name not in project.apps
            and child.name not in RESERVED_NAMES
            and (child / "__init__.py").is_file()
            and (child / "routes.py").is_file()
        ):
            findings.append(
                Finding(WARNING, f"'{child.name}' looks like an app but is not registered "
                                 f"(run: flask-utils register {child.name})")
            )

    if any(f.level == ERROR and f.message.startswith(REQUIRED_FILES) for f in findings):
        findings.append(Finding(WARNING, "skipped the application import check (required files missing)"))
        return findings

    findings.extend(_probe_app(project))
    return findings


def _probe_app(project: Project) -> List[Finding]:
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _PROBE],
            cwd=project.root, capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        return [Finding(ERROR, "building the application timed out after 60s")]
    if proc.returncode != 0:
        tail = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
        return [Finding(ERROR, f"create_app() failed: {tail}")]
    try:
        report = json.loads(proc.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return [Finding(ERROR, "could not read the application import check output")]

    found = [Finding(OK, "create_app() builds the application")]
    missing = [a for a in project.apps if a not in report["blueprints"]]
    for app in missing:
        found.append(Finding(ERROR, f"app '{app}' is registered but its blueprint is not loaded"))
    for rule, endpoints in sorted(report["duplicates"].items()):
        found.append(Finding(ERROR, f"URL {rule} is claimed by {', '.join(sorted(endpoints))}"))
    return found


def has_errors(findings: List[Finding]) -> bool:
    return any(f.level == ERROR for f in findings)


