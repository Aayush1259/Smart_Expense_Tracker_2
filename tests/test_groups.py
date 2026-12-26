import pytest

from expense_tracker import shared_section
from expense_tracker.groups import Groups
from expense_tracker.shared_section import SharedFrame
from expense_tracker.splitting import split


def test_only_your_share_is_your_spending(fresh_db):
    groups = Groups(fresh_db)
    trip = groups.add_group("Trip", ["Mia", "Leo"])
    shared = groups.add_expense(trip, "2026-12-01", "Hotel", "Housing", "You", split(9000, "equal", {"You": 1, "Mia": 1, "Leo": 1}))
    assert groups.balances(trip) == {"You": 6000, "Mia": -3000, "Leo": -3000}
    assert fresh_db.get_expenses()[0][2] == 30.0
    groups.add_payment(trip, "2026-12-02", "Mia", "You", 3000)
    assert groups.settle_up(trip) == [("Leo", "You", 3000)]
    groups.delete_expense(shared)
    assert fresh_db.get_expenses() == []


@pytest.mark.parametrize("name, people", [("Flat", ["Leo"]), ("", ["Leo"]), ("A", []), ("B", ["Mia", "mia"]), ("C", ["you"])])
def test_bad_groups_are_refused(fresh_db, name, people):
    groups = Groups(fresh_db)
    groups.add_group("Flat", ["Mia"])
    with pytest.raises(ValueError):
        groups.add_group(name, people)


def test_shared_screen(fresh_db, monkeypatch, window):
    changes, errors = [], []
    frame = SharedFrame(window, fresh_db, on_change=lambda: changes.append(1))
    frame.group_name.insert(0, "Trip")
    frame.group_people.insert(0, "Mia, Leo")
    frame.create_group()
    frame.description.insert(0, "pizza")
    frame.amount.insert(0, "30")
    frame.add_expense()
    assert frame.summary["text"] == "You are owed ₹20.00"
    assert len(changes) == 1
    frame.method.set("Percentages")
    frame.show_people()
    frame.description.insert(0, "pizza")
    frame.amount.insert(0, "30")
    monkeypatch.setattr(shared_section.messagebox, "showerror", lambda *a: errors.append(a))
    frame.add_expense()
    assert len(errors) == 1  # the percentages do not add up to 100
    for _ in range(2):
        frame.settle_list.selection_set(0)
        frame.mark_paid()
    assert frame.summary["text"] == "You are settled up"
