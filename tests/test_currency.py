from datetime import datetime, timedelta

import pytest

from expense_tracker.currency_converter import CurrencyConverter


@pytest.fixture
def converter(tmp_path, monkeypatch):
    monkeypatch.setattr(CurrencyConverter, "CACHE_FILE", str(tmp_path / "rates.json"))
    return CurrencyConverter()


def test_starting_up_makes_no_network_calls(converter):
    # conftest blocks the network; constructing the converter must not need it.
    assert converter.rates_cache == {}


def test_same_currency_is_one(converter):
    assert converter.get_conversion_rate("INR", "INR") == 1.0


def test_unknown_rate_is_none_not_one(converter):
    # Offline with no saved rate: refuse rather than store $100 as ₹100.
    assert converter.get_conversion_rate("USD", "INR") is None
    assert converter.convert_amount(100, "USD", "INR") is None


def test_uses_fresh_cached_rate_without_fetching(converter, monkeypatch):
    converter.rates_cache = {"USD": {"INR": 83.0}}
    converter.fetched["USD"] = datetime.now()
    monkeypatch.setattr(converter, "_fetch_rates_with_fallback", lambda c: pytest.fail("should not fetch"))
    assert converter.convert_amount(10, "USD", "INR") == 830.0


def test_refreshes_a_stale_rate(converter, monkeypatch):
    converter.rates_cache = {"USD": {"INR": 70.0}}
    converter.fetched["USD"] = datetime.now() - timedelta(days=3)
    monkeypatch.setattr(converter, "_fetch_rates_with_fallback", lambda c: {"INR": 84.0})
    assert converter.get_conversion_rate("USD", "INR") == 84.0
    assert converter.fetched["USD"] > datetime.now() - timedelta(minutes=1)


def test_falls_back_to_last_known_rate_when_offline(converter, monkeypatch):
    converter.rates_cache = {"USD": {"INR": 82.5}}
    converter.fetched["USD"] = datetime.now() - timedelta(days=3)
    monkeypatch.setattr(converter, "_fetch_rates_with_fallback", lambda c: None)
    assert converter.get_conversion_rate("USD", "INR") == 82.5


def test_negative_amount_is_rejected(converter):
    assert converter.convert_amount(-5, "INR", "INR") is None


def test_saved_rates_survive_a_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(CurrencyConverter, "CACHE_FILE", str(tmp_path / "rates.json"))
    first = CurrencyConverter()
    monkeypatch.setattr(first, "_fetch_rates_with_fallback", lambda c: {"INR": 90.0})
    assert first.get_conversion_rate("EUR", "INR") == 90.0
    second = CurrencyConverter()
    assert second.rates_cache["EUR"]["INR"] == 90.0


def test_reading_one_currency_does_not_make_another_look_new(converter, monkeypatch):
    converter.rates_cache = {"EUR": {"INR": 50.0}}
    converter.fetched["EUR"] = datetime.now() - timedelta(days=90)
    monkeypatch.setattr(converter, "_fetch_rates_with_fallback", lambda c: {"INR": {"USD": 88.0, "EUR": 105.0}[c]})
    assert converter.get_conversion_rate("USD", "INR") == 88.0
    assert converter.get_conversion_rate("EUR", "INR") == 105.0
