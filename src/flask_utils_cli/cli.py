"""Click commands for flask-utils-cli."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

import click

from . import __version__
from .checks import ERROR, OK, WARNING, has_errors, run_checks
from .logs import LEVELS, LevelFilter, follow, tail_logs
from .project import (
    MARKER,
    RESERVED_NAMES,
    Project,
    ProjectError,
    find_project_root,
    require_project_root,
)
from .project_scaffold import write_project
from .scaffold import ScaffoldError, validate_name, write_app

PYTEST_NO_TESTS = 5  # pytest exit code when nothing was collected


def _load_project() -> Project:
    try:
        return Project.load(require_project_root())
    except ProjectError as exc:
        raise click.ClickException(str(exc)) from exc


def _run_startapp(name: str, directory: Optional[str], force: bool, register: bool = True) -> None:
    if directory is None:
        root = find_project_root()
        destination = root or Path.cwd()
    else:
        destination = Path(directory).resolve()
        if not destination.exists():
            raise click.ClickException(f"Destination '{directory}' does not exist.")
        root = find_project_root(destination)

    project: Optional[Project] = None
    if root is not None and destination == root:
        try:
            project = Project.load(root)
        except ProjectError as exc:
            raise click.ClickException(str(exc)) from exc
        if name in RESERVED_NAMES:
            raise click.ClickException(
                f"'{name}' is reserved in a project (it would shadow a project module)."
            )

    try:
        files = write_app(name, destination, force=force)
    except ScaffoldError as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(f"Created app '{name}' at {destination / name}")
    for path in files:
        click.echo(f"  {path.relative_to(destination)}")
    click.echo("")

    if project is not None and register:
        added = project.register(name)
        state = "Registered" if added else "Already registered"
        click.echo(f"{state} '{name}' in {MARKER}; the app factory loads it automatically.")
    elif project is not None:
        click.echo(f"Not registered (--no-register). Add it later with: flask-utils register {name}")
    else:
        click.echo("Register it in your app factory:")
        click.echo(f"    from {name} import bp")
        click.echo("    app.register_blueprint(bp)")


@click.command()
@click.argument("name")
@click.option(
    "-d", "--directory", default=None,
    help="Where to create the app package (default: the project root, or the current directory).",
)
@click.option("--force", is_flag=True, help="Overwrite an existing app folder.")
@click.option("--no-register", is_flag=True, help="Inside a project, do not register the app.")
def startapp(name: str, directory: Optional[str], force: bool, no_register: bool) -> None:
    """Create a new Flask app package (blueprint, templates, test) and register it."""
    _run_startapp(name, directory, force, register=not no_register)


@click.command()
@click.argument("name")
@click.option(
    "-d", "--directory", default=".", show_default=True,
    help="Where to create the project folder.",
)
@click.option("--force", is_flag=True, help="Overwrite files in an existing project folder.")
def startproject(name: str, directory: str, force: bool) -> None:
    """Create a new Flask project (app factory, config, logging, tests)."""
    destination = Path(directory).resolve()
    if not destination.exists():
        raise click.ClickException(f"Destination '{directory}' does not exist.")
    try:
        files = write_project(name, destination, force=force)
    except ScaffoldError as exc:
        raise click.ClickException(str(exc)) from exc

    root = destination / name
    click.echo(f"Created project '{name}' at {root}")
    for path in files:
        click.echo(f"  {path.relative_to(root)}")
    click.echo("")
    click.echo("Next steps:")
    click.echo(f"    cd {name}")
    click.echo("    python -m venv .venv && source .venv/bin/activate")
    click.echo("    pip install -r requirements-dev.txt")
    click.echo("    flask-utils startapp blog")
    click.echo("    flask-utils run")


@click.command()
def listapps() -> None:
    """Display the applications registered in this project."""
    project = _load_project()
    click.echo(f"Project: {project.name} ({project.root})")
    if not project.apps:
        click.echo("No apps registered. Create one with: flask-utils startapp NAME")
        return
    width = max(len(a) for a in project.apps)
    for app in project.apps:
        ok = (project.app_dir(app) / "__init__.py").is_file()
        status = click.style("ok", fg="green") if ok else click.style("missing folder", fg="red")
        click.echo(f"  {app.ljust(width)}  {status}")


@click.command()
@click.argument("name")
def register(name: str) -> None:
    """Register an existing app folder (the inverse of unregister)."""
    project = _load_project()
    try:
        validate_name(name)
    except ScaffoldError as exc:
        raise click.ClickException(str(exc)) from exc
    if name in RESERVED_NAMES:
        raise click.ClickException(f"'{name}' is a reserved name.")
    if not (project.app_dir(name) / "__init__.py").is_file():
        raise click.ClickException(
            f"No app package '{name}' found in {project.root}. Create it with: flask-utils startapp {name}"
        )
    if project.register(name):
        click.echo(f"Registered '{name}'.")
    else:
        click.echo(f"'{name}' is already registered.")


@click.command()
@click.argument("name")
def unregister(name: str) -> None:
    """Stop loading an app. Its files are kept."""
    project = _load_project()
    if not project.unregister(name):
        registered = ", ".join(project.apps) or "none"
        raise click.ClickException(f"'{name}' is not registered (registered apps: {registered}).")
    click.echo(f"Unregistered '{name}'. Its folder was left untouched.")


def _pytest(cwd: Path, args: List[str]) -> int:
    return subprocess.call([sys.executable, "-m", "pytest", *args], cwd=cwd)


def _split_app_argument(project: Project, args: Tuple[str, ...]) -> Tuple[Optional[str], List[str]]:
    """The first argument is an app name if registered; otherwise everything is pytest's."""
    if not args or args[0].startswith("-"):
        return None, list(args)
    first = args[0]
    if first in project.apps:
        return first, list(args[1:])
    if (project.root / first).exists() or any(c in first for c in "/\\:"):
        return None, list(args)  # a pytest path or node id
    registered = ", ".join(project.apps) or "none"
    raise click.ClickException(f"'{first}' is not a registered app (registered apps: {registered}).")


@click.command(
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True}
)
@click.argument("args", nargs=-1, type=click.UNPROCESSED)
def test(args: Tuple[str, ...]) -> None:
    """Run tests: `test` (project + every app), `test APP`, extra args go to pytest.

    Examples: flask-utils test | flask-utils test seo | flask-utils test seo -k meta -x
    """
    project = _load_project()
    app, extra = _split_app_argument(project, args)

    targets: List[Tuple[str, Path]] = []
    if app is not None:
        if not (project.app_dir(app) / "tests").is_dir():
            raise click.ClickException(f"App '{app}' has no tests/ folder.")
        targets.append((app, project.app_dir(app)))
    else:
        if (project.root / "tests").is_dir():
            targets.append(("project", project.root))
        targets.extend(
            (a, project.app_dir(a)) for a in project.apps if (project.app_dir(a) / "tests").is_dir()
        )
    if not targets:
        raise click.ClickException("No tests found.")

    failed: List[str] = []
    for label, cwd in targets:
        click.echo(click.style(f"== {label} ==", bold=True))
        code = _pytest(cwd, ["tests", *extra])
        if code not in (0, PYTEST_NO_TESTS):
            failed.append(label)
    click.echo("")
    if failed:
        click.echo(click.style(f"FAILED: {', '.join(failed)}", fg="red"))
        sys.exit(1)
    click.echo(click.style(f"All test suites passed ({len(targets)}).", fg="green"))


@click.command()
def check() -> None:
    """Check the project configuration."""
    project = _load_project()
    findings = run_checks(project)
    marks = {
        OK: click.style("ok     ", fg="green"),
        WARNING: click.style("warning", fg="yellow"),
        ERROR: click.style("error  ", fg="red"),
    }
    for finding in findings:
        click.echo(f"  {marks[finding.level]}  {finding.message}")
    errors = sum(f.level == ERROR for f in findings)
    warnings = sum(f.level == WARNING for f in findings)
    click.echo("")
    click.echo(f"{errors} error(s), {warnings} warning(s).")
    if has_errors(findings):
        sys.exit(1)


@click.command()
@click.option("-n", "--lines", default=50, show_default=True, type=click.IntRange(min=0),
              help="How many recent lines to show.")
@click.option("-f", "--follow", "follow_logs", is_flag=True, help="Keep streaming new lines (Ctrl+C to stop).")
@click.option("--level", type=click.Choice(LEVELS, case_sensitive=False),
              help="Only show this level and above.")
def logs(lines: int, follow_logs: bool, level: Optional[str]) -> None:
    """Display the application log (logs/app.log)."""
    project = _load_project()
    path = project.log_path
    flt = LevelFilter(level)
    offset = 0

    if path.is_file():
        recent, offset = tail_logs(path, lines, flt)
        for line in recent:
            click.echo(line)
        if not recent and not follow_logs:
            click.echo("No matching log lines.")
    elif follow_logs:
        click.echo(f"Waiting for {path.relative_to(project.root)} ...", err=True)
    else:
        click.echo(f"No log file yet ({path.relative_to(project.root)}). Run the project to create it.")
        return

    if follow_logs:
        try:
            for line in follow(path, flt, offset=offset):
                click.echo(line)
        except KeyboardInterrupt:
            pass


@click.command()
@click.option("--host", default="127.0.0.1", show_default=True)
@click.option("--port", default=5000, show_default=True, type=int)
@click.option("--debug/--no-debug", default=True, show_default=True, help="Debugger and reloader.")
def run(host: str, port: int, debug: bool) -> None:
    """Start the development server."""
    project = _load_project()
    env = os.environ.copy()
    env.setdefault("APP_ENV", "development")
    env["FLASK_DEBUG"] = "1" if debug else "0"
    command = [sys.executable, "-m", "flask", "--app", "wsgi", "run", "--host", host, "--port", str(port)]
    try:
        code = subprocess.call(command, cwd=project.root, env=env)
    except KeyboardInterrupt:
        code = 0
    sys.exit(code)


@click.group()
@click.version_option(__version__, prog_name="flask-utils")
def main() -> None:
    """Django-style helpers for Flask projects."""


for _command in (startproject, startapp, listapps, register, unregister, test, check, logs, run):
    main.add_command(_command)
