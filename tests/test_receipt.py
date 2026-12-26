import pytest

from expense_tracker.receipt_capture import _extract_amount, _extract_description_and_category
from expense_tracker.validators import ExpenseValidator


@pytest.mark.parametrize(("text", "amount"), [
    ("Total 1234.56\nThank you", "1234.56"),
    ("Total: 1,234.56", "1234.56"),
    ("Subtotal: 40.00\nTotal: 45.00", "45.00"),
    ("₹12500", "12500.00"),
])
def test_the_whole_amount_is_read(text, amount):
    assert _extract_amount(text) == amount


@pytest.mark.parametrize("text", ["City Pharmacy", "Grand Hotel", "zzqx"])
def test_the_category_is_one_the_app_can_save(text):
    category = _extract_description_and_category(text)[1]
    assert category is None or category in ExpenseValidator.VALID_CATEGORIES
