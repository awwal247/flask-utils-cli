# Changelog

## 0.2.2

- Fix the development server in generated projects: `Running on ...` and the per-request lines are printed in the terminal again (they were only written to `logs/app.log`).
- Keep terminal colour codes out of `logs/app.log`.
- Remove the duplicate `pytest` entry from the `dev` extra (it is now a normal dependency).
- Ignore local virtual environments and release helper scripts in `.gitignore`.

## 0.2.1

- Refresh the generated browser success page with a cream, black and orange editorial design.
- Change the package author metadata to Dev Awwal.
- Install pytest as a package dependency so `flask-utils test` is available after the normal package install.
- Document `flask-utils` as the primary CLI for help and project commands; Flask's own `flask` command remains available for the registered Flask integrations.
- Add release metadata and CLI-help regression tests.

## 0.2.0

- Add `startproject`: app factory, per-environment config, rotating file logging, `/health`, tests, CI-ready layout.
- `startapp` now registers the app in `flask_utils.json` when run inside a project (`--no-register` to opt out) and rejects names that would shadow project modules.
- Add `listapps`, `register` and `unregister` (files are never deleted).
- Add `test` and `test APP` (each suite runs in its own process; extra arguments go to pytest).
- Add `check` (required files, registry vs. folders, unregistered apps, `create_app()` import, duplicate URL rules).
- Add `logs` with `-n`, `-f` (rotation-safe) and `--level`.
- Add `run` (development server for the project's `wsgi.py`).
- All commands are also exposed as `flask <command>` plugins (except `run`).
- `startapp -d` now defaults to the project root (or the current directory outside a project).

## 0.1.0

- Add the `flask startapp` Flask CLI command.
- Add the standalone `flask-utils startapp` command.
- Generate a runnable Flask application with `app.py` and `create_app()`.
- Add a responsive success page with a short bottom-up confetti animation.
- Add a Learn Flask link to the official Flask tutorial.
- Generate an app route, local template, and pytest smoke test.
