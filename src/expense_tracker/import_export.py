"""
Import and backup/restore.

Importing reads CSV or Excel files into the database through the same validation as
manual entry. Backup copies the live SQLite database safely; restore only accepts a
file that really is an expense database and keeps a copy of the current one first.
(Exporting lives in export.py.)
"""

from __future__ import annotations

import logging
import re
import shutil
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List

import pandas as pd

from .database import Database

# Required columns for import processing
REQUIRED_COLUMNS = ["date", "amount", "category", "description"]
MAX_IMPORT_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_IMPORT_ROWS = 10_000


@dataclass
class ImportResult:
    imported: int = 0
    skipped: int = 0
    errors: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.imported > 0


class Import:
    """Imports expense data from CSV and Excel files."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.last_result = ImportResult()

    def from_csv(self, filename: str) -> bool:
        return self._read(filename, lambda f: pd.read_csv(f, nrows=MAX_IMPORT_ROWS + 1))

    def from_excel(self, filename: str) -> bool:
        return self._read(filename, lambda f: pd.read_excel(f, sheet_name="Expenses", nrows=MAX_IMPORT_ROWS + 1))

    def _read(self, filename: str, reader) -> bool:
        self.last_result = ImportResult()
        try:
            size = Path(filename).stat().st_size
            if size > MAX_IMPORT_BYTES:
                self.last_result.errors.append("The file is larger than 10 MB.")
                return False
            df = reader(filename)
        except Exception as e:  # unreadable or wrong format
            logging.error("Import read error: %s", e)
            self.last_result.errors.append("The file could not be read. Check that it is a valid CSV or Excel file.")
            return False
        if len(df) > MAX_IMPORT_ROWS:
            self.last_result.errors.append(f"The file has more than {MAX_IMPORT_ROWS:,} rows.")
            return False
        return self._process_import(df)

    def _process_import(self, df: pd.DataFrame) -> bool:
        result = self.last_result
        df = df.copy()
        # Files saved by older versions have a column named Amount (₹).
        df.columns = [str(col).split("(")[0].strip().lower() for col in df.columns]
        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            result.errors.append(f"Missing required columns: {', '.join(missing)}")
            return False

        day_first = _is_day_first(df["date"])
        for _, row in df[REQUIRED_COLUMNS].iterrows():
            day = _parse_date(row["date"], day_first)
            amount = _parse_amount(row["amount"])
            category = "" if pd.isna(row["category"]) else str(row["category"]).strip()
            description = "" if pd.isna(row["description"]) else str(row["description"]).strip()
            if day is None or amount is None:
                result.skipped += 1
                continue
            if self.db.insert_expense(day, amount, category, description):
                result.imported += 1
            else:
                result.skipped += 1
        logging.info("Import finished: %d imported, %d skipped", result.imported, result.skipped)
        return result.ok


_NUMERIC_DATE = re.compile(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-]\d")


def _is_day_first(values: Any) -> bool:
    """05/12/2026 can be 5 December or May 12. Another date in the same file often shows which.

    If none does, the day is read first, as it is written in India.
    """
    dates = [m for m in (_NUMERIC_DATE.match(str(v)) for v in values) if m]
    return any(int(m[1]) > 12 for m in dates) or not any(int(m[2]) > 12 for m in dates)


def _parse_date(value: Any, day_first: bool = True) -> str | None:
    """Accept dates as text or as spreadsheet dates; return YYYY-MM-DD or None."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    day_first = day_first and bool(_NUMERIC_DATE.match(str(value)))
    parsed = pd.to_datetime(value, errors="coerce", dayfirst=day_first)
    return None if pd.isna(parsed) else parsed.strftime("%Y-%m-%d")


def _parse_amount(value: Any) -> float | None:
    """Accept 1234.5, "1,234.50" or "₹1,234.50" (the app's own export format)."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    text = str(value).replace("₹", "").replace(",", "").strip()
    try:
        return round(float(text), 2)
    except ValueError:
        return None


def is_expense_database(path: str) -> bool:
    """True if the file is a SQLite database with an expenses table."""
    try:
        with open(path, "rb") as f:
            if f.read(16) != b"SQLite format 3\x00":
                return False
        conn = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
        try:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(expenses)")}
            return {"id", "date", "amount", "category"} <= cols
        finally:
            conn.close()
    except (OSError, sqlite3.Error):
        return False


class BackupRestore:
    """Database backup and restore."""

    @staticmethod
    def backup_database(db_filename: str, backup_filename: str) -> bool:
        """Copy the live database with SQLite's backup API (safe while the app is open)."""
        try:
            src = sqlite3.connect(db_filename)
            dst = sqlite3.connect(backup_filename)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
            logging.info("Backup written to %s", backup_filename)
            return True
        except sqlite3.Error as e:
            logging.error("Backup error: %s", e)
            return False

    @staticmethod
    def restore_database(backup_filename: str, db_filename: str) -> bool:
        """Replace the database with a backup, after checking it is an expense database.

        The current database is kept next to it as *.before-restore.db.
        """
        if not is_expense_database(backup_filename):
            logging.error("Restore refused: %s is not an expense database", backup_filename)
            return False
        try:
            current = Path(db_filename)
            if current.exists():
                shutil.copy2(current, current.with_suffix(".before-restore.db"))
            shutil.copy2(backup_filename, current)
            logging.info("Database restored from %s", backup_filename)
            return True
        except OSError as e:
            logging.error("Restore error: %s", e)
            return False
