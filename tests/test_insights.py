import numpy as np
import pandas as pd

from expense_tracker import ml


def monthly_expenses(months: int, base: float = 1000.0, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for m, start in enumerate(pd.date_range("2024-01-01", periods=months, freq="MS")):
        for day in (3, 12, 24):
            rows.append({"date": start + pd.Timedelta(days=day), "amount": base / 3 + rng.normal(0, 30) + m * 5, "category": "Food"})
    return pd.DataFrame(rows)


def test_monthly_forecast_needs_a_year_of_history():
    assert ml.forecast_expenses_enhanced(monthly_expenses(11), horizons=[1]) == {}


def test_monthly_forecast_with_enough_history():
    result = ml.forecast_expenses_enhanced(monthly_expenses(14), horizons=[1, 3])
    assert set(result) == {1, 3}
    one = result[1]
    assert {"forecast", "lower", "upper"} <= set(one.columns)
    assert (one["lower"] <= one["forecast"]).all() and (one["forecast"] <= one["upper"]).all()


def test_daily_forecast_needs_ninety_days():
    short = pd.DataFrame({"date": pd.date_range("2026-01-01", periods=60), "amount": 100.0})
    assert ml.forecast_expenses_daily_enhanced(short, horizons_days=[7]) == {}


def test_only_high_amounts_are_flagged():
    history = pd.Series([18, 20, 22, 15, 30, 12, 25, 19, 21, 17, 16, 24])
    flagged, reason = ml.anomaly_with_reason(200, history)
    assert flagged and "times the usual" in reason
    assert not ml.is_unusually_high(25, history)
    assert not ml.is_unusually_high(1, history)
    assert not ml.is_unusually_high(200, history[:9])


def test_categorise_common_descriptions():
    assert ml.categorize_expense("Uber ride to airport") == "Transport"
    assert ml.categorize_expense("lunch with Mia") == "Food"
    assert ml.categorize_expense("rent") == "Housing"


def test_category_is_left_open_when_unsure():
    assert ml.categorize_expense("zzqx") is None
    assert ml.categorize_expense("") is None
    assert ml.suggest_category_with_uncertainty("zzqx")["uncertain"]
