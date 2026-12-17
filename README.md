# flask-utils-cli

Django-style commands for Flask: create a project, add apps, run, test, check and read logs.

## Install

```bash
pip install flask-utils-cli
```

Use `flask-utils --help` to see the package commands. `flask-utils` is the primary command-line interface; the package also registers compatible commands with Flask's `flask` CLI.

## Quick start

```bash
flask-utils startproject mysite
cd mysite
pip install -r requirements-dev.txt
flask-utils startapp blog
flask-utils run
```

Open http://127.0.0.1:5000/blog/ . Every command is also available as `flask <command>` (except `run`, which Flask already provides).

## Commands

| Command | Function |
| --- | --- |
| `startproject NAME` | Create a Flask project (app factory, config, logging, tests) |
| `startapp NAME` | Create an app package and register it |
| `register NAME` | Register an existing app folder |
| `unregister NAME` | Stop loading an app (files are kept) |
| `listapps` | Display registered apps |
| `run` | Start the development server (`--host`, `--port`, `--no-debug`) |
| `test` | Run project tests, then every app's tests |
| `test APP` | Run one app's tests, e.g. `flask-utils test seo -k meta -x` |
| `check` | Validate project configuration (exit code 1 on errors) |
| `logs` | Show `logs/app.log` (`-n 100`, `-f` to follow, `--level WARNING`) |

Outside a project, `startapp` keeps working standalone and prints how to register the blueprint by hand.

## Project layout

```text
mysite/
  flask_utils.json     # registry of installed apps (managed by the CLI)
  factory.py           # create_app(): config, logging, loads every registered app, /health
  config.py            # Development / Testing / Production (APP_ENV)
  wsgi.py              # flask --app wsgi run | gunicorn wsgi:app
  conftest.py  pytest.ini  tests/
  logs/                # app.log (rotating)
  requirements.txt  requirements-dev.txt  .env.example  .gitignore  README.md
  blog/                # created by startapp
```

Apps are loaded from `flask_utils.json` at startup, so `startapp`, `register` and `unregister` never edit Python source.

Production notes: set `APP_ENV=production` and `SECRET_KEY`. On read-only hosts (for example serverless platforms) set `LOG_TO_FILE=0`; file logging also degrades to a warning automatically if the log folder is not writable.

## Generated app

```text
blog/
  __init__.py
  app.py
  routes.py
  templates/blog/index.html
  tests/test_blog.py
```

Standalone, `cd blog && flask run` serves the welcome page. `startapp` options: `-d, --directory PATH`, `--force`, `--no-register`.

## Scope

This package focuses on scaffolding and project tooling. Authentication, migrations and forms remain the job of Flask-Login, Flask-Migrate, Flask-WTF and friends.

## Development

```bash
pip install -e ".[dev]"
pytest
```
