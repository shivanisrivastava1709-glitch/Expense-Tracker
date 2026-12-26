"""Shared fixtures. Tests never touch the real expense_tracker.db."""
import os
import tempfile

import pytest

from database import db

# app.py creates and seeds the database on import, so redirect it first.
_import_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
db.DB_PATH = os.path.join(_import_dir.name, "import.db")

from app import app as flask_app  # noqa: E402


@pytest.fixture
def app(tmp_path, monkeypatch):
    """The Flask app backed by a fresh, seeded temporary database."""
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    flask_app.config["TESTING"] = True
    return flask_app
