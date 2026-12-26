from datetime import date, timedelta

from expense_tracker.import_export import BackupRestore


def test_database_lives_in_the_data_folder(fresh_db, tmp_path):
    assert fresh_db.db_path == tmp_path / "expense_tracker.db"
    assert fresh_db.db_path.exists()


def test_add_read_update_delete(fresh_db):
    assert fresh_db.insert_expense("2026-01-15", 250.0, "Food", "Lunch")
    rows = fresh_db.get_expenses()
    assert len(rows) == 1
    expense_id, day, amount, category, description = rows[0]
    assert (day, amount, category, description) == ("2026-01-15", 250.0, "Food", "Lunch")

    assert fresh_db.update_expense(expense_id, "2026-01-16", 300.0, "Food", "Dinner")
    assert fresh_db.get_expenses()[0][1:] == ("2026-01-16", 300.0, "Food", "Dinner")

    assert fresh_db.delete_expense(expense_id)
    assert fresh_db.get_expenses() == []


def test_invalid_expenses_are_rejected(fresh_db):
    assert not fresh_db.insert_expense("15/01/2026", 10.0, "Food", "bad date")
    assert not fresh_db.insert_expense("2026-01-15", 0, "Food", "zero")
    assert not fresh_db.insert_expense("2026-01-15", -5, "Food", "negative")
    assert not fresh_db.insert_expense("2026-01-15", 1_000_000, "Food", "at the database limit")
    far_future = (date.today() + timedelta(days=500)).isoformat()
    assert not fresh_db.insert_expense(far_future, 10.0, "Food", "too far ahead")
    assert fresh_db.get_expenses() == []


def test_foreign_amount_is_not_saved_when_no_rate_is_known(fresh_db):
    # Offline, no saved rate: the expense must not be stored at a 1:1 rate.
    assert not fresh_db.insert_expense("2026-01-15", 100.0, "Food", "Dinner abroad", currency="USD")
    assert fresh_db.get_expenses() == []


def test_foreign_amount_is_converted_with_a_known_rate(fresh_db, monkeypatch):
    monkeypatch.setattr(fresh_db.currency_converter, "get_conversion_rate", lambda f, t="INR": 83.0)
    assert fresh_db.insert_expense("2026-01-15", 10.0, "Food", "Coffee", currency="USD")
    assert fresh_db.get_expenses()[0][2] == 830.0


def test_filters_and_summary(fresh_db):
    fresh_db.insert_expense("2026-01-01", 100.0, "Food", "a")
    fresh_db.insert_expense("2026-02-01", 50.0, "Transport", "b")
    fresh_db.insert_expense("2026-03-01", 25.0, "Food", "c")
    assert len(fresh_db.get_expenses_by_category("Food")) == 2
    assert len(fresh_db.get_expenses_by_date_range("2026-01-15", "2026-02-15")) == 1
    summary = fresh_db.get_expense_summary()
    assert summary["count"] == 3 and summary["total"] == 175.0


def test_backup_and_restore_use_the_real_database(fresh_db, tmp_path):
    fresh_db.insert_expense("2026-01-01", 100.0, "Food", "before backup")
    fresh_db.conn.commit()
    backup = tmp_path / "backup.db"
    assert BackupRestore.backup_database(str(fresh_db.db_path), str(backup))
    assert backup.stat().st_size > 0

    fresh_db.insert_expense("2026-01-02", 50.0, "Food", "after backup")
    fresh_db.conn.close()
    fresh_db.conn = None
    assert BackupRestore.restore_database(str(backup), str(fresh_db.db_path))

    from expense_tracker.database import Database

    restored = Database()
    assert [r[4] for r in restored.get_expenses()] == ["before backup"]
    restored.conn.close()


def test_changing_or_deleting_a_missing_expense_is_not_a_success(fresh_db):
    assert not fresh_db.delete_expense(99)
    assert not fresh_db.update_expense(99, "2026-01-16", 300.0, "Food", "Dinner")


def test_restore_works_while_the_app_is_open(fresh_db, tmp_path):
    fresh_db.insert_expense("2026-01-01", 100.0, "Food", "before backup")
    backup = tmp_path / "backup.db"
    assert BackupRestore.backup_database(str(fresh_db.db_path), str(backup))
    fresh_db.insert_expense("2026-01-02", 50.0, "Food", "after backup")
    assert BackupRestore.restore_database(str(backup), str(fresh_db.db_path))
    assert [r[4] for r in fresh_db.get_expenses()] == ["before backup"]
    assert fresh_db.insert_expense("2026-01-03", 5.0, "Food", "new")
