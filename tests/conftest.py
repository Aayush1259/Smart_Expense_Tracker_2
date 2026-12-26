"""Test setup: every run uses a fresh data folder and no network."""

import os
import tempfile

import pytest

# Set before any app module is imported: modules read the data folder at import time.
os.environ["EXPENSE_TRACKER_DATA_DIR"] = tempfile.mkdtemp(prefix="expense-tracker-tests-")
# Draw charts without opening a window for each one.
os.environ["MPLBACKEND"] = "Agg"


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


@pytest.fixture
def window(monkeypatch):
    """A hidden app window. Dialogs and browser pages stay closed too, so tests never pop up."""
    import tkinter as tk
    import webbrowser

    start = tk.Toplevel.__init__

    def hidden(self, *args, **kwargs):
        start(self, *args, **kwargs)
        self.withdraw()

    monkeypatch.setattr(tk.Toplevel, "__init__", hidden)
    monkeypatch.setattr(tk.Misc, "grab_set", lambda self: None)
    monkeypatch.setattr(webbrowser, "open", lambda *args, **kwargs: True)
    for attempt in range(3):
        try:
            root = tk.Tk()
            break
        except tk.TclError:  # Windows can fail when many windows start at once
            if attempt == 2:
                raise
    root.withdraw()
    yield root
    root.destroy()
