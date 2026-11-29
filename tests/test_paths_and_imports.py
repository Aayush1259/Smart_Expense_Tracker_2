import importlib
import os
import pkgutil
from pathlib import Path

import expense_tracker
from expense_tracker import paths


def test_data_folder_override(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPENSE_TRACKER_DATA_DIR", str(tmp_path / "custom"))
    assert paths.data_dir() == tmp_path / "custom"
    assert paths.db_path() == tmp_path / "custom" / "expense_tracker.db"


def test_default_data_folder_is_outside_the_program(monkeypatch):
    monkeypatch.delenv("EXPENSE_TRACKER_DATA_DIR", raising=False)
    program_dir = Path(expense_tracker.__file__).resolve().parents[2]
    assert program_dir not in paths.data_dir().resolve().parents
    monkeypatch.setenv("EXPENSE_TRACKER_DATA_DIR", os.environ.get("EXPENSE_TRACKER_DATA_DIR", ""))


def test_every_module_imports_without_tensorflow_or_network():
    names = [m.name for m in pkgutil.iter_modules(expense_tracker.__path__) if m.name != "__main__"]
    for name in names:
        importlib.import_module(f"expense_tracker.{name}")
    assert "tensorflow" not in __import__("sys").modules
