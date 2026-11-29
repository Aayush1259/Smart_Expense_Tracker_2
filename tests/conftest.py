"""Test setup: every run uses a fresh data folder and no network."""

import os
import tempfile

import pytest

# Set before any app module is imported: modules read the data folder at import time.
os.environ["EXPENSE_TRACKER_DATA_DIR"] = tempfile.mkdtemp(prefix="expense-tracker-tests-")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail loudly if code tries to reach the internet; tests stub what they need."""
    import requests

    def blocked(*args, **kwargs):
        raise requests.ConnectionError("network disabled in tests")

    monkeypatch.setattr(requests, "get", blocked)


@pytest.fixture
def fresh_db(monkeypatch, tmp_path):
    """A Database backed by its own empty file."""
    monkeypatch.setenv("EXPENSE_TRACKER_DATA_DIR", str(tmp_path))
    from expense_tracker.database import Database

    db = Database()
    yield db
    if db.conn:
        db.conn.close()
