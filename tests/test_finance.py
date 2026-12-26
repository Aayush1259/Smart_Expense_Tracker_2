"""The money calculations, checked against answers worked out by hand."""
from datetime import date

import pandas as pd
import pytest
from dateutil.relativedelta import relativedelta

from expense_tracker import ml
from expense_tracker.budget_manager import BudgetManager

THIS_MONTH = date.today().replace(day=1)


def month(back, day=1):
    return THIS_MONTH - relativedelta(months=back) + relativedelta(days=day - 1)


def expenses(rows):
    data = pd.DataFrame(rows, columns=["date", "amount", "category", "description"])
    return data.assign(date=pd.to_datetime(data["date"]))


@pytest.fixture
def steady():
    """14 months of rent 2000 and 20 lunches of 150. The current month has only just started."""
    rows = [(month(0), 150, "Food", "lunch")]
    for back in range(1, 15):
        rows.append((month(back), 2000, "Housing", "rent"))
        rows += [(month(back, day), 150, "Food", "lunch") for day in range(1, 21)]
    return expenses(rows)


def test_a_steady_month_is_forecast_at_the_same_amount(steady):
    result = ml.forecast_expenses_enhanced(steady, [1])[1]
    assert result["forecast"].iloc[0] == pytest.approx(5000)
    assert result["date"].iloc[0].strftime("%Y-%m") == THIS_MONTH.strftime("%Y-%m")


def test_an_average_month_counts_months_without_spending():
    data = expenses([(month(4), 400, "Food", "x"), (month(1), 1200, "Shopping", "x"), (month(0), 9, "Food", "x")])
    assert ml.average_month(data).to_dict() == {"Food": 100, "Shopping": 300}


def test_health_grades_ignore_the_unfinished_month(steady):
    assert {s["category"]: s["grade"] for s in ml.category_health_scores(steady)} == {"Food": "B", "Housing": "B"}


def test_budget_suggestion_and_status_use_the_right_months(steady, tmp_path):
    budgets = BudgetManager(str(tmp_path))
    assert budgets.suggest_budget_adjustments(steady)["Food"]["suggested"] == pytest.approx(3300)
    budgets.set_category_budget("Food", 1000)
    later = pd.concat([steady, expenses([(month(-1), 5000, "Food", "booked for next month")])])
    assert budgets.check_budget_status(later)["Food"]["spent"] == 150


def test_an_unfinished_month_is_compared_with_the_same_days():
    data = expenses([(d, 100, "Food", "x") for d in pd.date_range("2026-10-01", "2026-12-10")])
    current, previous, days = ml.compare_months(data, date(2026, 12, 10))
    assert (current["amount"].sum(), previous["amount"].sum()) == (1000, 1000)
    assert days == "Day 1 to 10 of both months"
    current, previous, days = ml.compare_months(data[data["date"] < "2026-12-01"], date(2026, 12, 10))
    assert (current["amount"].sum(), previous["amount"].sum(), days) == (3000, 3100, "Whole months")


def test_what_if_starts_from_an_average_month(steady):
    result = ml.what_if_projection(steady, {"Food": 0.1})
    assert (result["baseline"], result["net"]) == (pytest.approx(5000), pytest.approx(300))


def test_savings_are_counted_once_per_category(steady):
    levers = ml.budget_levers(steady, 700)
    assert [(lever["category"], lever["cut_pct"]) for lever in levers] == [("Food", 0.2), ("Housing", 0.05)]
    assert sum(lever["savings"] for lever in ml.budget_levers(steady, 99999)) == pytest.approx(1000)


def test_a_savings_goal_lowers_what_can_be_spent(steady):
    assert ml.goals_projection(steady, 500) == {"baseline": pytest.approx(5000), "target_spend": pytest.approx(4500)}


def debt(balance, apr, payment):
    return {"balance": balance, "apr": apr, "min_payment": payment}


def test_one_debt_matches_the_loan_formula():
    # 1200 at 12% a year with 106.62 a month is the standard 12 month loan. Its interest is 79.43.
    plan = ml.payoff_schedule([debt(1200, 12, 106.62)])
    assert plan["months"] == 12
    assert plan["total_interest"] == pytest.approx(79.43, abs=0.05)


def test_the_payment_of_a_cleared_debt_goes_to_the_next():
    plan = ml.payoff_schedule([debt(100, 0, 100), debt(1000, 0, 100)])
    assert (plan["months"], plan["total_interest"]) == (6, 0)  # 200 a month for 1100, not 100 a month


def test_avalanche_costs_no_more_than_snowball():
    plans = ml.debt_helper_summary([debt(5000, 30, 150), debt(1000, 5, 50)], extra_payment=100)
    assert plans["avalanche"]["total_interest"] < plans["snowball"]["total_interest"]


def test_a_debt_that_only_grows_is_never_cleared():
    assert ml.payoff_schedule([debt(10000, 36, 100)])["months"] is None


def test_a_store_is_compared_with_the_month_before():
    rows = [(d, 100, "Food", "cafe") for d in pd.date_range("2026-01-01", "2026-12-10")]
    rows += [(d, 2000, "Housing", "rent") for d in pd.date_range("2026-01-01", "2026-12-01", freq="MS")]
    stores = ml.vendor_insights(expenses(rows), date(2026, 12, 10))
    assert {s["description"]: s["growth_pct"] for s in stores} == {"rent": 0, "cafe": 0}
