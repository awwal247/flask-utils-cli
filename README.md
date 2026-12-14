# flask-utils-cli

A Django-style `startapp` command for Flask. Generate a ready-to-run Flask app package with a Blueprint, a welcome page, and a pytest smoke test.

## Install

```bash
pip install flask-utils-cli
```

## Create an app

Inside an existing Flask project (with `FLASK_APP` configured), use the native Flask CLI command:

```bash
flask startapp blog
```

Or use the standalone command without a Flask application context:

```bash
flask-utils startapp blog
```

Both commands create the same app package.

## Run the generated app

```bash
cd blog
flask run
```

Open http://127.0.0.1:5000 in your browser. The generated app serves a responsive success page with a brief confetti animation and a **Learn Flask** button linking to the official Flask tutorial. The app's Blueprint route is available at `/blog/`.

The generated `app.py` exposes both `app` and `create_app`, so it can also be selected explicitly with `flask --app app run`.

## Generated structure

```text
blog/
  __init__.py
  app.py
  routes.py
  templates/
    blog/
      index.html
  tests/
    test_blog.py
```

To register the Blueprint in a larger project, import and register it in your app factory:

```python
from blog import bp
app.register_blueprint(bp)
```

## Options

- `-d, --directory PATH` — where to create the app (default: current directory)
- `--force` — allow writing into an existing app folder

## Scope

This package focuses on scaffolding. Authentication, migrations, and forms remain the responsibility of Flask-Login, Flask-Migrate, Flask-WTF, and other Flask extensions.

## Development

```bash
pip install -e ".[dev]"
pytest
```
