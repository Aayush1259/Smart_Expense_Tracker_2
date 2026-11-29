from datetime import date, timedelta
from unittest import mock

import pytest

from expense_tracker.validators import ExpenseValidator, ValidationError


def test_accepts_a_normal_expense():
    ok, err = ExpenseValidator.validate_expense("2026-01-15", 120.5, "Food", "Groceries", "INR", "weekly")
    assert ok and err is None


@pytest.mark.parametrize(
    "date_str",
    ["2026-13-01", "15-01-2026", "", "yesterday", None],
)
def test_rejects_bad_dates(date_str):
    with pytest.raises(ValidationError):
        ExpenseValidator.validate_date(date_str)


def test_works_on_leap_day():
    # The old check used now().replace(year + 1), which fails on 29 February.
    from expense_tracker import validators

    leap_day = validators.datetime(2028, 2, 29, 12, 0)
    with mock.patch.object(validators, "datetime", wraps=validators.datetime) as dt:
        dt.now.return_value = leap_day
        assert ExpenseValidator.validate_date("2028-02-29")


def test_rejects_dates_far_in_the_future():
    with pytest.raises(ValidationError):
        ExpenseValidator.validate_date((date.today() + timedelta(days=400)).isoformat())


@pytest.mark.parametrize("amount", [0, -1, 1_000_000, float("nan"), float("inf"), "12"])
def test_rejects_bad_amounts(amount):
    with pytest.raises(ValidationError):
        ExpenseValidator.validate_amount(amount)


def test_rejects_unknown_category():
    ok, err = ExpenseValidator.validate_expense("2026-01-15", 10, "", "x", "INR", "")
    assert not ok and "Category" in err
