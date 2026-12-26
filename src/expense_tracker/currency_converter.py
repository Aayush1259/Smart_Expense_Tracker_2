"""
Currency Converter Module (Enhanced)

Handles real-time currency conversion with intelligent caching.
Automatically fetches latest rates on app startup and provides fallback mechanisms.
"""

import requests
import logging
import json
import os
from typing import Dict, Optional
from datetime import datetime

from .paths import data_dir

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


class CurrencyConverter:
    """Handles real-time currency conversion with intelligent caching and fallbacks."""
    
    # Primary API - free, reliable, no key required
    PRIMARY_API = "https://api.exchangerate-api.com/v4/latest"
    # Fallback API - alternative source for reliability
    FALLBACK_API = "https://open.er-api.com/v6/latest"
    # Backup API - last resort
    BACKUP_API = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies"
    
    # Cache file for persistent storage of rates
    CACHE_FILE = str(data_dir() / "exchange_rates_cache.json")
    CACHE_DURATION = 86400  # Cache for 24 hours (in seconds)
    
    # Supported currencies
    SUPPORTED_CURRENCIES = ["INR", "USD", "EUR", "GBP", "JPY", "AUD", "CAD"]
    
    def __init__(self, base_currency: str = "USD"):
        """
        Initialize the currency converter.
        
        Args:
            base_currency: Base currency code (default: USD)
        """
        self.base_currency = base_currency
        self.rates_cache: Dict[str, Dict[str, float]] = {}
        self.fetched: Dict[str, datetime] = {}  # when the rates of each currency were read
        # Only read the saved cache here. Rates are fetched when first needed, so the
        # app starts instantly and works offline.
        self._load_persistent_cache()
    
    def _load_persistent_cache(self) -> None:
        """Load rates from persistent cache file if available."""
        try:
            if os.path.exists(self.CACHE_FILE):
                with open(self.CACHE_FILE, 'r') as f:
                    cache_data = json.load(f)
                    self.rates_cache = cache_data.get('rates', {})
                    self.fetched = {c: datetime.fromisoformat(t) for c, t in cache_data.get('fetched', {}).items()}
                    logging.info("Loaded persistent exchange rate cache")
        except Exception as e:
            logging.warning(f"Failed to load persistent cache: {e}")
    
    def _save_persistent_cache(self) -> None:
        """Save rates to persistent cache file."""
        try:
            cache_data = {
                'rates': self.rates_cache,
                'fetched': {c: t.isoformat() for c, t in self.fetched.items()}
            }
            with open(self.CACHE_FILE, 'w') as f:
                json.dump(cache_data, f)
            logging.info("Saved exchange rate cache to disk")
        except Exception as e:
            logging.warning(f"Failed to save persistent cache: {e}")
    
    def get_conversion_rate(self, from_currency: str, to_currency: str = "INR") -> Optional[float]:
        """
        Get conversion rate between two currencies.

        Uses the cached rate while it is less than a day old; otherwise fetches a fresh
        one. If fetching fails, the last known rate is used. Returns None when no rate is
        known at all, so callers never store an amount converted at a made-up 1:1 rate.
        """
        if from_currency == to_currency:
            return 1.0

        cached = self.rates_cache.get(from_currency, {}).get(to_currency)
        if cached is not None and self._is_fresh(from_currency):
            return cached

        try:
            rates = self._fetch_rates_with_fallback(from_currency)
        except Exception as e:  # network or parsing problem
            logging.error(f"Currency rate fetch failed: {e}")
            rates = None
        if rates and to_currency in rates:
            self.rates_cache[from_currency] = rates
            self.fetched[from_currency] = datetime.now()
            self._save_persistent_cache()
            return rates[to_currency]

        if cached is not None:
            logging.warning(f"Using last known {from_currency}->{to_currency} rate (could not refresh)")
            return cached
        logging.warning(f"No exchange rate available for {from_currency} to {to_currency}")
        return None
    
    def _fetch_rates_with_fallback(self, currency: str) -> Optional[Dict[str, float]]:
        """
        Fetch exchange rates with multiple fallback options.
        
        Args:
            currency: Currency code to get rates for
        
        Returns:
            Dictionary of rates or None if all APIs fail
        """
        # Try primary API first
        rates = self._try_primary_api(currency)
        if rates:
            logging.info(f"Got rates from primary API for {currency}")
            return rates
        
        # Try fallback API
        rates = self._try_fallback_api(currency)
        if rates:
            logging.info(f"Got rates from fallback API for {currency}")
            return rates
        
        # Try backup API
        rates = self._try_backup_api(currency)
        if rates:
            logging.info(f"Got rates from backup API for {currency}")
            return rates
        
        logging.warning(f"All APIs failed for {currency}, using cached rates if available")
        return None
    
    def _try_primary_api(self, currency: str) -> Optional[Dict[str, float]]:
        """
        Try fetching from exchangerate-api.com (primary source).
        
        Args:
            currency: Currency code
        
        Returns:
            Dictionary of rates or None
        """
        try:
            response = requests.get(
                f"{self.PRIMARY_API}/{currency}",
                timeout=5,
                headers={'User-Agent': 'ExpenseTracker/1.0'}
            )
            response.raise_for_status()
            data = response.json()
            rates = data.get("rates", {})
            
            # Filter to only supported currencies
            filtered_rates = {k: v for k, v in rates.items() if k in self.SUPPORTED_CURRENCIES}
            return filtered_rates if filtered_rates else None
        except requests.exceptions.Timeout:
            logging.debug("Primary API timeout")
        except requests.exceptions.ConnectionError:
            logging.debug("Primary API connection error")
        except Exception as e:
            logging.debug(f"Primary API error: {e}")
        return None
    
    def _try_fallback_api(self, currency: str) -> Optional[Dict[str, float]]:
        """
        Try fetching from open.er-api.com (fallback source).
        
        Args:
            currency: Currency code
        
        Returns:
            Dictionary of rates or None
        """
        try:
            response = requests.get(
                f"{self.FALLBACK_API}/{currency}",
                timeout=5,
                headers={'User-Agent': 'ExpenseTracker/1.0'}
            )
            response.raise_for_status()
            data = response.json()
            rates = data.get("rates", {})
            
            # Filter to only supported currencies
            filtered_rates = {k: v for k, v in rates.items() if k in self.SUPPORTED_CURRENCIES}
            return filtered_rates if filtered_rates else None
        except requests.exceptions.Timeout:
            logging.debug("Fallback API timeout")
        except requests.exceptions.ConnectionError:
            logging.debug("Fallback API connection error")
        except Exception as e:
            logging.debug(f"Fallback API error: {e}")
        return None
    
    def _try_backup_api(self, currency: str) -> Optional[Dict[str, float]]:
        """
        Try fetching from CDN backup API.
        
        Args:
            currency: Currency code
        
        Returns:
            Dictionary of rates or None
        """
        try:
            currency_lower = currency.lower()
            response = requests.get(
                f"{self.BACKUP_API}/{currency_lower}.json",
                timeout=5,
                headers={'User-Agent': 'ExpenseTracker/1.0'}
            )
            response.raise_for_status()
            data = response.json()
            # Extract rates from nested structure
            rates = data.get(currency_lower, {})
            
            # Filter to only supported currencies
            filtered_rates = {k.upper(): v for k, v in rates.items() if k.upper() in self.SUPPORTED_CURRENCIES}
            return filtered_rates if filtered_rates else None
        except requests.exceptions.Timeout:
            logging.debug("Backup API timeout")
        except requests.exceptions.ConnectionError:
            logging.debug("Backup API connection error")
        except Exception as e:
            logging.debug(f"Backup API error: {e}")
        return None
    
    def _is_fresh(self, currency: str) -> bool:
        """True if the rates of this currency are less than a day old."""
        read = self.fetched.get(currency)
        return read is not None and (datetime.now() - read).total_seconds() < self.CACHE_DURATION
    
    def convert_amount(self, amount: float, from_currency: str, to_currency: str = "INR") -> Optional[float]:
        """
        Convert amount from one currency to another.

        Returns the converted amount rounded to 2 decimal places, or None when the
        amount is negative or no exchange rate is available.
        """
        if amount < 0:
            logging.warning(f"Negative amount provided: {amount}")
            return None

        rate = self.get_conversion_rate(from_currency, to_currency)
        if rate is None:
            return None
        converted = round(amount * rate, 2)
        logging.debug(f"Converted {amount} {from_currency} to {converted} {to_currency} (rate: {rate})")
        return converted
    
    def get_all_supported_currencies(self) -> list:
        """
        Get list of all supported currencies.
        
        Returns:
            List of currency codes
        """
        return self.SUPPORTED_CURRENCIES.copy()


# Shared instance: loads saved rates; fetches fresh ones only when a conversion needs them
_converter = CurrencyConverter()


def convert_to_inr(amount: float, currency: str = "USD") -> Optional[float]:
    """
    Convenience function for converting to INR.
    
    Args:
        amount: Amount to convert
        currency: Source currency code (default: USD)
    
    Returns:
        Amount in INR rounded to 2 decimal places
    """
    return _converter.convert_amount(amount, currency, "INR")


def convert_currency(amount: float, from_currency: str, to_currency: str) -> Optional[float]:
    """
    General currency conversion function.
    
    Args:
        amount: Amount to convert
        from_currency: Source currency code
        to_currency: Target currency code
    
    Returns:
        Converted amount
    """
    return _converter.convert_amount(amount, from_currency, to_currency)



def get_supported_currencies() -> list:
    """
    Get list of all supported currencies.
    
    Returns:
        List of currency codes
    """
    return _converter.get_all_supported_currencies()
