# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Spendly — a Flask + SQLite expense tracker built as a step-by-step teaching project. Much of the app is intentionally unimplemented: placeholder routes in `app.py` return strings like `"Add expense — coming in Step 7"`, and `database/db.py` is only a comment describing what to build. When implementing a feature, follow the step numbering and the contracts described in those placeholders.

## Commands

The virtualenv lives in `myenv/` (Windows layout: `myenv/Scripts/`).

```bash
myenv/Scripts/activate            # or: myenv\Scripts\activate in PowerShell
pip install -r requirements.txt
python app.py                     # dev server on http://localhost:5001 (debug=True)
pytest                            # run all tests (pytest + pytest-flask)
pytest tests/test_x.py::test_name # run a single test
```

There is no `tests/` directory yet; pytest-flask expects an `app` fixture in `conftest.py` returning the Flask app.

## Architecture

- `app.py` — single module holding the Flask app and every route. No blueprints or app factory. Real routes: `/`, `/register`, `/login`, `/terms`, `/privacy` (GET only, render templates). Placeholders: `/logout` (Step 3), `/profile` (Step 4), `/expenses/add` (Step 7), `/expenses/<id>/edit` (Step 8), `/expenses/<id>/delete` (Step 9).
- `database/db.py` — to be written in Step 1. Planned API: `get_db()` (SQLite connection with `row_factory` and foreign keys enabled), `init_db()` (`CREATE TABLE IF NOT EXISTS`), `seed_db()` (sample dev data). The DB file `expense_tracker.db` is gitignored.
- `templates/` — Jinja2; every page extends `base.html` (navbar, footer, blocks `title`, `head`, `content`, `scripts`). `login.html` and `register.html` already contain `POST` forms to `/login` and `/register` and render an `{{ error }}` variable, but the routes currently only accept GET — adding POST handling is part of the auth steps.
- `static/css/style.css` holds global styles; page-specific CSS (e.g. `landing.css`) is injected via the `head` block. `static/js/main.js` is an empty stub for future features.
- UI copy targets Indian users (amounts in rupees).
