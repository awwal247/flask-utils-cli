"""Click commands for flask-utils-cli."""
from __future__ import annotations

from pathlib import Path

import click

from . import __version__
from .scaffold import ScaffoldError, write_app


def _run_startapp(name: str, directory: str, force: bool) -> None:
    destination = Path(directory).resolve()
    if not destination.exists():
        raise click.ClickException(f"Destination '{directory}' does not exist.")
    try:
        files = write_app(name, destination, force=force)
    except ScaffoldError as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(f"Created app '{name}' at {destination / name}")
    for path in files:
        click.echo(f"  {path.relative_to(destination)}")
    click.echo("")
    click.echo("Register it in your app factory:")
    click.echo(f"    from {name} import bp")
    click.echo(f"    app.register_blueprint(bp)")


@click.command()
@click.argument("name")
@click.option(
    "-d", "--directory", default=".", show_default=True,
    help="Where to create the app package.",
)
@click.option("--force", is_flag=True, help="Overwrite an existing app folder.")
def startapp(name: str, directory: str, force: bool) -> None:
    """Create a new Flask app package (blueprint, templates, test)."""
    _run_startapp(name, directory, force)


@click.group()
@click.version_option(__version__, prog_name="flask-utils")
def main() -> None:
    """Django-style helpers for Flask projects."""


main.add_command(startapp)
