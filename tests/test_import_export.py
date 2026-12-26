import csv

import pandas as pd
import pytest
from openpyxl import load_workbook

from expense_tracker.export import Export, safe_cell
from expense_tracker.import_export import MAX_IMPORT_ROWS, BackupRestore, Import, is_expense_database


def write_csv(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False)
    return str(path)


def test_import_counts_good_and_bad_rows(fresh_db, tmp_path):
    path = write_csv(
        tmp_path / "in.csv",
        [
            {"date": "2026-01-05", "amount": "120.50", "category": "Food", "description": "Lunch"},
            {"date": "2026-01-06", "amount": "₹1,250.00", "category": "Shopping", "description": "Shoes"},
            {"date": "not a date", "amount": "10", "category": "Food", "description": "bad"},
            {"date": "2026-01-07", "amount": "-4", "category": "Food", "description": "negative"},
        ],
    )
    importer = Import(fresh_db)
    assert importer.from_csv(path)
    assert (importer.last_result.imported, importer.last_result.skipped) == (2, 2)
    assert sorted(r[2] for r in fresh_db.get_expenses()) == [120.5, 1250.0]


def test_import_reports_missing_columns(fresh_db, tmp_path):
    importer = Import(fresh_db)
    assert not importer.from_csv(write_csv(tmp_path / "x.csv", [{"when": "2026-01-01", "cost": 3}]))
    assert "Missing required columns" in importer.last_result.errors[0]


def test_import_rejects_huge_files(fresh_db, tmp_path):
    rows = [{"date": "2026-01-01", "amount": 1, "category": "Food", "description": "x"}] * (MAX_IMPORT_ROWS + 1)
    importer = Import(fresh_db)
    assert not importer.from_csv(write_csv(tmp_path / "big.csv", rows))
    assert fresh_db.get_expenses() == []


@pytest.mark.parametrize("kind", ["csv", "excel"])
def test_export_then_import_round_trips(fresh_db, tmp_path, kind):
    fresh_db.insert_expense("2026-02-01", 1234.5, "Food", "Groceries")
    before = [row[1:] for row in fresh_db.get_expenses()]
    out = str(tmp_path / ("out.csv" if kind == "csv" else "out.xlsx"))
    assert getattr(Export(fresh_db), f"to_{kind}")(out)
    fresh_db.delete_expense(fresh_db.get_expenses()[0][0])
    assert getattr(Import(fresh_db), f"from_{kind}")(out)
    assert [row[1:] for row in fresh_db.get_expenses()] == before


def test_excel_can_add_up_the_amounts(fresh_db, tmp_path):
    fresh_db.insert_expense("2026-02-01", 1234.5, "Food", "Groceries")
    assert Export(fresh_db).to_excel(str(tmp_path / "e.xlsx"))
    assert load_workbook(tmp_path / "e.xlsx")["Expenses"]["C2"].value == 1234.5


def test_a_file_from_an_older_version_still_opens(fresh_db, tmp_path):
    path = write_csv(tmp_path / "old.csv", [{"Date": "2026-02-01", "Amount (₹)": "₹1,234.50", "Category": "Food", "Description": "x"}])
    assert Import(fresh_db).from_csv(path)
    assert fresh_db.get_expenses()[0][2] == 1234.5


@pytest.mark.parametrize("text", ["=HYPERLINK(\"http://x\")", "+1+1", "-2", "@SUM(A1)"])
def test_spreadsheet_formulas_are_neutralised(text):
    assert safe_cell(text) == "'" + text
    assert safe_cell("Lunch") == "Lunch" and safe_cell(12.5) == 12.5


def test_exports_do_not_contain_live_formulas(fresh_db, tmp_path):
    fresh_db.insert_expense("2026-02-01", 10, "Food", "=cmd|' /C calc'!A0")
    csv_path, xlsx_path = tmp_path / "e.csv", tmp_path / "e.xlsx"
    assert Export(fresh_db).to_csv(str(csv_path))
    assert Export(fresh_db).to_excel(str(xlsx_path))
    with open(csv_path, encoding="utf-8-sig") as f:
        assert list(csv.reader(f))[1][4].startswith("'=")
    sheet = load_workbook(xlsx_path)["Expenses"]
    assert sheet.cell(row=2, column=5).value.startswith("'=")
    assert {"Monthly Summary", "Weekly Summary", "Yearly Summary"} <= set(load_workbook(xlsx_path).sheetnames)


def test_restore_refuses_files_that_are_not_backups(fresh_db, tmp_path):
    fake = tmp_path / "evil.db"
    fake.write_bytes(b"not a database at all")
    assert not is_expense_database(str(fake))
    assert not BackupRestore.restore_database(str(fake), str(fresh_db.db_path))


def test_restore_keeps_a_copy_of_the_current_database(fresh_db, tmp_path):
    fresh_db.insert_expense("2026-01-01", 5, "Food", "x")
    backup = tmp_path / "b.db"
    assert BackupRestore.backup_database(str(fresh_db.db_path), str(backup))
    assert is_expense_database(str(backup))
    fresh_db.conn.close()
    fresh_db.conn = None
    assert BackupRestore.restore_database(str(backup), str(fresh_db.db_path))
    assert fresh_db.db_path.with_suffix(".before-restore.db").exists()


@pytest.mark.parametrize(("written", "saved"), [
    (["05/12/2025", "25/12/2025"], ["2025-12-05", "2025-12-25"]),
    (["05/12/2025", "12/25/2025"], ["2025-05-12", "2025-12-25"]),
    (["05-12-2025", "2025-11-03"], ["2025-11-03", "2025-12-05"]),
])
def test_dates_are_read_the_way_the_file_writes_them(fresh_db, tmp_path, written, saved):
    rows = [{"date": d, "amount": 5, "category": "Food", "description": "x"} for d in written]
    assert Import(fresh_db).from_csv(write_csv(tmp_path / "d.csv", rows))
    assert sorted(r[1] for r in fresh_db.get_expenses()) == saved
