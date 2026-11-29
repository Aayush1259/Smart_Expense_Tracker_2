"""Where the app keeps its files.

Everything lives in one per-user folder, never inside the program folder:
  Windows  %APPDATA%\\SmartExpenseTracker
  macOS    ~/Library/Application Support/SmartExpenseTracker
  Linux    ~/.local/share/SmartExpenseTracker
Set EXPENSE_TRACKER_DATA_DIR to use another folder (tests do this).
"""

from __future__ import annotations

import os
from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "SmartExpenseTracker"


def data_dir() -> Path:
    override = os.environ.get("EXPENSE_TRACKER_DATA_DIR")
    path = Path(override) if override else Path(user_data_dir(APP_NAME, appauthor=False))
    path.mkdir(parents=True, exist_ok=True)
    return path


def db_path() -> Path:
    return data_dir() / "expense_tracker.db"
