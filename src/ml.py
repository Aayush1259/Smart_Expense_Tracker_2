"""
Machine Learning Module

Enhanced machine learning functions for expense forecasting, categorization,
anomaly detection, and expense comparison. Includes comprehensive error handling
and validation for all functions.
"""

import logging
from typing import Dict, Optional, List, Tuple
import numpy as np
import pandas as pd
from pathlib import Path
import json
from sklearn.linear_model import LinearRegression
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import IsolationForest
from utils import parse_dates

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
ANOMALY_EXPECTED_FILE = DATA_DIR / "anomaly_expected.json"
CATEGORY_FEEDBACK_FILE = DATA_DIR / "category_feedback.json"
DEBT_STORE_FILE = DATA_DIR / "debts.json"

# Utility helpers for confidence intervals
def _prediction_interval(y_true: np.ndarray, y_pred: np.ndarray, z: float = 1.96) -> float:
    """Return a symmetric error margin based on residual std and z-score."""
    if len(y_true) != len(y_pred) or len(y_true) == 0:
        return 0.0
    residuals = y_true - y_pred
    std = np.std(residuals)
    return float(z * std)


def _load_json_store(path: Path) -> dict:
    try:
        if path.exists():
            return json.loads(path.read_text())
    except Exception:
        return {}
    return {}


def _save_json_store(path: Path, payload: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2))
    except Exception as e:
        logging.error(f"Failed saving {path.name}: {e}")

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


def format_currency(amount: float) -> str:
    """Format amount as INR currency."""
    try:
        return f"₹{float(amount):,.2f}"
    except (ValueError, TypeError):
        return "₹0.00"


def _validate_dataframe(data: pd.DataFrame, min_rows: int = 1, required_columns: list = None) -> bool:
    """
    Validate DataFrame for ML operations.
    
    Args:
        data: DataFrame to validate
        min_rows: Minimum number of rows required
        required_columns: List of required column names
    
    Returns:
        True if valid, False otherwise
    """
    if data is None or not isinstance(data, pd.DataFrame):
        logging.error("Input is not a valid DataFrame")
        return False
    
    if data.empty:
        logging.warning("DataFrame is empty")
        return False
    
    if len(data) < min_rows:
        logging.warning(f"DataFrame has {len(data)} rows, minimum {min_rows} required")
        return False
    
    if required_columns:
        missing = [col for col in required_columns if col not in data.columns]
        if missing:
            logging.error(f"Missing required columns: {missing}")
            return False
    
    return True


def forecast_expenses(data: pd.DataFrame, periods: int = 1) -> Optional[pd.DataFrame]:
    """
    Baseline monthly linear regression forecast (kept for compatibility).
    """
    return forecast_expenses_enhanced(data, horizons=[periods]).get(periods) if periods >= 1 else None


def forecast_expenses_enhanced(data: pd.DataFrame, horizons: List[int] = None) -> Dict[int, pd.DataFrame]:
    """
    Forecast future expenses with multi-horizon support and confidence bands.
    Uses linear regression over monthly aggregates with residual-based intervals.
    
    Args:
        data: DataFrame with 'date' and 'amount'
        horizons: list of month counts to forecast (default [1, 3])
    Returns:
        dict[horizon] -> DataFrame with columns: date, forecast, lower, upper
    """
    try:
        horizons = horizons or [1, 3]
        if not _validate_dataframe(data, min_rows=3, required_columns=['date', 'amount']):
            logging.error("Cannot forecast: insufficient data")
            return {}

        data = parse_dates(data, "date")
        df = data.copy().set_index("date")
        monthly = df.resample("M").sum().reset_index()
        if len(monthly) < 2:
            logging.warning("Less than 2 months of data for forecasting")
            return {}

        monthly["month_num"] = np.arange(len(monthly))
        X = monthly[["month_num"]].values
        y = monthly["amount"].values
        if np.any(np.isnan(y)) or np.any(np.isinf(y)):
            logging.error("Invalid values in amount data")
            return {}

        model = LinearRegression()
        model.fit(X, y)
        y_hat = model.predict(X)
        margin = _prediction_interval(y, y_hat)

        results: Dict[int, pd.DataFrame] = {}
        last_date = monthly["date"].max()
        for h in horizons:
            if h < 1:
                continue
            future_idx = np.arange(len(monthly), len(monthly) + h)
            future = pd.DataFrame(future_idx, columns=["month_num"])
            pred = model.predict(future)
            future_dates = pd.date_range(last_date + pd.offsets.MonthBegin(1), periods=h, freq="M")
            df_out = pd.DataFrame({
                "date": future_dates,
                "forecast": pred,
                "lower": pred - margin,
                "upper": pred + margin,
            })
            results[h] = df_out
        logging.info(f"Generated enhanced forecasts for horizons: {results.keys()}")
        return results
    except Exception as e:
        logging.error(f"Error in forecast_expenses_enhanced: {e}")
        return {}


def forecast_expenses_daily_enhanced(data: pd.DataFrame, horizons_days: List[int] = None) -> Dict[int, pd.DataFrame]:
    """Daily horizon forecast with confidence bands using linear regression over daily sums."""
    try:
        horizons_days = horizons_days or [7, 30, 90]
        if not _validate_dataframe(data, min_rows=5, required_columns=['date', 'amount']):
            return {}
        data = parse_dates(data, "date")
        df = data.copy().set_index("date")
        daily = df.resample("D").sum().reset_index()
        if len(daily) < 5:
            return {}
        daily["day_num"] = np.arange(len(daily))
        X = daily[["day_num"]].values
        y = daily["amount"].values
        if np.any(np.isnan(y)) or np.any(np.isinf(y)):
            return {}
        model = LinearRegression()
        model.fit(X, y)
        y_hat = model.predict(X)
        margin = _prediction_interval(y, y_hat)
        results: Dict[int, pd.DataFrame] = {}
        last_date = daily["date"].max()
        for h in horizons_days:
            if h < 1:
                continue
            future_idx = np.arange(len(daily), len(daily) + h)
            future = pd.DataFrame(future_idx, columns=["day_num"])
            pred = model.predict(future)
            future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=h, freq="D")
            df_out = pd.DataFrame({
                "date": future_dates,
                "forecast": pred,
                "lower": pred - margin,
                "upper": pred + margin,
            })
            results[h] = df_out
        return results
    except Exception as e:
        logging.error(f"Error in forecast_expenses_daily_enhanced: {e}")
        return {}


def forecast_summary(forecast_df: pd.DataFrame) -> str:
    """Return a concise insight string for a forecast frame."""
    try:
        if forecast_df is None or forecast_df.empty:
            return "No forecast available."
        slope = np.polyfit(range(len(forecast_df)), forecast_df["forecast"], 1)[0]
        direction = "rising" if slope > 0 else "falling" if slope < 0 else "flat"
        low = forecast_df["lower"].min() if "lower" in forecast_df else forecast_df["forecast"].min()
        high = forecast_df["upper"].max() if "upper" in forecast_df else forecast_df["forecast"].max()
        return f"Forecast is {direction}; expected band ₹{low:,.0f} - ₹{high:,.0f}."
    except Exception:
        return "Forecast insight unavailable."


def forecast_expenses_lstm(data: pd.DataFrame, periods: int = 1) -> Optional[pd.DataFrame]:
    """
    Forecast future expenses using a simple LSTM model.
    
    Args:
        data: DataFrame with 'date' and 'amount' columns
        periods: Number of periods to forecast
    
    Returns:
        DataFrame with forecast dates and values, or None on error
    """
    try:
        # Validate inputs
        if not _validate_dataframe(data, min_rows=3, required_columns=['date', 'amount']):
            logging.error("Cannot forecast: insufficient data")
            return None
        
        if periods < 1:
            logging.error("Periods must be >= 1")
            return None
        
        # Parse dates and aggregate monthly expense data
        data = parse_dates(data, "date")
        df = data.copy().set_index("date")
        monthly = df.resample("M").sum().reset_index()
        
        if len(monthly) < 2:
            logging.warning("Less than 2 months of data for LSTM forecasting")
            return None
        
        monthly["month_num"] = np.arange(len(monthly))
        
        # Prepare data for LSTM
        X = monthly[["month_num"]].values
        y = monthly["amount"].values
        
        if np.any(np.isnan(y)) or np.any(np.isinf(y)):
            logging.error("Invalid values in amount data")
            return None
        
        X_lstm = X.reshape((X.shape[0], 1, X.shape[1]))
        
        # Build and train LSTM model
        model = Sequential()
        model.add(LSTM(50, activation='relu', input_shape=(X_lstm.shape[1], X_lstm.shape[2])))
        model.add(Dense(1))
        model.compile(optimizer='adam', loss='mse')
        model.fit(X_lstm, y, epochs=200, verbose=0)
        
        # Predict future values
        future_vals = np.array([[len(monthly) + i] for i in range(periods)])
        future_lstm = future_vals.reshape((periods, 1, 1))
        pred = model.predict(future_lstm, verbose=0)
        last_date = monthly["date"].max()
        future_dates = pd.date_range(last_date + pd.offsets.MonthBegin(1), periods=periods, freq="M")
        
        forecast_df = pd.DataFrame({"date": future_dates, "forecast": pred.flatten()})
        logging.info(f"LSTM forecast generated for {periods} periods")
        return forecast_df
        
    except Exception as e:
        logging.error(f"Error in forecast_expenses_lstm: {e}")
        return None


def categorize_expense(description: str) -> str:
    """
    Categorize an expense based on its description using Naive Bayes classifier.
    
    Args:
        description: Expense description text
    
    Returns:
        Category string
    """
    try:
        if not description or not isinstance(description, str):
            logging.warning("Invalid description provided")
            return "Other"
        
        description = description.strip()
        if not description:
            return "Other"
        
        texts = [
            "lunch restaurant food dinner",
            "uber taxi bus transport",
            "rent apartment housing",
            "electricity water utilities",
            "movie cinema entertainment",
            "doctor hospital healthcare",
            "books school education",
            "shopping mall clothes",
            "insurance policy",
            "miscellaneous"
        ]
        labels = [
            "Food", "Transport", "Housing", "Utilities", "Entertainment", 
            "Healthcare", "Education", "Shopping", "Insurance", "Other"
        ]
        
        vec = TfidfVectorizer()
        X_train = vec.fit_transform(texts)
        clf = MultinomialNB()
        clf.fit(X_train, labels)
        X_input = vec.transform([description])
        prediction = clf.predict(X_input)
        return prediction[0] if prediction.size > 0 else "Other"
        
    except Exception as e:
        logging.error(f"Error categorizing expense: {e}")
        return "Other"


def update_category_feedback(description: str, category: str, amount: float = 0.0) -> None:
    """Persist lightweight feedback to bias future categorizations."""
    try:
        if not description or not category:
            return
        store = _load_json_store(CATEGORY_FEEDBACK_FILE)
        bucket = store.get("counts", {}) if isinstance(store, dict) else {}
        tokens = [t for t in description.lower().split() if len(t) >= 3][:10]
        for tok in tokens:
            cat_counts = bucket.get(tok, {})
            cat_counts[category] = cat_counts.get(category, 0) + 1
            bucket[tok] = cat_counts
        store["counts"] = bucket
        _save_json_store(CATEGORY_FEEDBACK_FILE, store)
    except Exception as e:
        logging.error(f"Failed to update category feedback: {e}")


def _feedback_bias(description: str) -> Dict[str, float]:
    """Return bias scores per category from stored feedback tokens."""
    store = _load_json_store(CATEGORY_FEEDBACK_FILE)
    counts = store.get("counts", {}) if isinstance(store, dict) else {}
    tokens = [t for t in description.lower().split() if len(t) >= 3][:10]
    scores: Dict[str, float] = {}
    for tok in tokens:
        tok_counts = counts.get(tok, {})
        for cat, c in tok_counts.items():
            scores[cat] = scores.get(cat, 0) + float(c)
    return scores


def enhanced_categorize_expense(description: str) -> str:
    """
    Categorize an expense using advanced NLP techniques.
    
    Args:
        description: Expense description text
    
    Returns:
        Category string
    """
    return categorize_expense(description)


def fraud_detection(new_amount: float, hist: pd.Series) -> bool:
    """
    Detect if a new expense is anomalous compared to historical expenses.
    
    Args:
        new_amount: New expense amount
        hist: Historical expense amounts
    
    Returns:
        True if anomalous, False otherwise
    """
    try:
        if not isinstance(new_amount, (int, float)):
            logging.error("Invalid new_amount type")
            return False
        
        if not isinstance(hist, pd.Series):
            logging.error("Invalid history type")
            return False
        
        if hist.empty or len(hist) < 10:
            # Use statistical rule for insufficient data
            hist_clean = hist.dropna()
            if hist_clean.empty:
                return False
            mean, std = hist_clean.mean(), hist_clean.std()
            if std == 0 or np.isnan(std):
                return False
            return new_amount > mean + 2 * std
        
        # Use IsolationForest for sufficient data
        hist_clean = hist.dropna()
        if len(hist_clean) < 10:
            return False
        
        X = hist_clean.values.reshape(-1, 1)
        iso = IsolationForest(contamination=0.05, random_state=0)
        iso.fit(X)
        return iso.predict([[new_amount]])[0] == -1
        
    except Exception as e:
        logging.error(f"Error in fraud detection: {e}")
        return False


def anomaly_with_reason(new_amount: float, hist: pd.Series) -> Tuple[bool, str]:
    """Wrapper returning anomaly flag and rationale string."""
    try:
        if not isinstance(hist, pd.Series) or hist.empty:
            return False, "Insufficient history"
        hist_clean = hist.dropna()
        if hist_clean.empty:
            return False, "No valid history"
        mean, std = hist_clean.mean(), hist_clean.std()
        if std == 0 or np.isnan(std):
            return False, "Stable history"
        z = (new_amount - mean) / std
        flagged = abs(z) > 2.5
        return flagged, f"Z={z:.2f} vs mean {format_currency(mean)}"
    except Exception as e:
        logging.error(f"Error in anomaly_with_reason: {e}")
        return False, "Error evaluating anomaly"


def _anomaly_key(category: str, date_val: pd.Timestamp, amount: float) -> str:
    return f"{category}|{str(date_val.date())}|{round(float(amount or 0), 0)}"


def load_expected_anomalies() -> set:
    raw = _load_json_store(ANOMALY_EXPECTED_FILE)
    return set(raw.get("expected", [])) if isinstance(raw, dict) else set()


def mark_anomaly_expected(category: str, date_val: pd.Timestamp, amount: float) -> None:
    key = _anomaly_key(category, date_val, amount)
    store = _load_json_store(ANOMALY_EXPECTED_FILE)
    expected = set(store.get("expected", [])) if isinstance(store, dict) else set()
    expected.add(key)
    _save_json_store(ANOMALY_EXPECTED_FILE, {"expected": sorted(expected)})


def detect_recent_anomalies(data: pd.DataFrame, max_items: int = 10) -> List[Dict[str, any]]:
    """Flag recent expenses that deviate strongly from category history."""
    try:
        if not _validate_dataframe(data, min_rows=5, required_columns=['date', 'amount', 'category']):
            return []
        data = parse_dates(data.copy(), "date").sort_values("date")
        results = []
        expected = load_expected_anomalies()
        recent = data.tail(max_items)
        for _, row in recent.iterrows():
            cat = row.get("category", "?")
            amt = float(row.get("amount", 0) or 0)
            hist = data[(data["category"] == cat) & (data["date"] < row["date"])]
            flagged, reason = anomaly_with_reason(amt, hist["amount"] if not hist.empty else pd.Series([], dtype=float))
            key = _anomaly_key(cat, row["date"], amt)
            if flagged and key not in expected:
                results.append({"category": cat, "amount": amt, "reason": reason, "date": row["date"]})
        return results
    except Exception as e:
        logging.error(f"Error detecting recent anomalies: {e}")
        return []


def categorize_expense_with_confidence(description: str) -> Tuple[str, float]:
    """Return category and a simple confidence score using TF-IDF + NB."""
    try:
        if not description or not isinstance(description, str):
            return "Other", 0.0
        description = description.strip()
        if not description:
            return "Other", 0.0
        texts = [
            "lunch restaurant food dinner",
            "uber taxi bus transport",
            "rent apartment housing",
            "electricity water utilities",
            "movie cinema entertainment",
            "doctor hospital healthcare",
            "books school education",
            "shopping mall clothes",
            "insurance policy",
            "miscellaneous"
        ]
        labels = [
            "Food", "Transport", "Housing", "Utilities", "Entertainment",
            "Healthcare", "Education", "Shopping", "Insurance", "Other"
        ]
        vec = TfidfVectorizer()
        X_train = vec.fit_transform(texts)
        clf = MultinomialNB()
        clf.fit(X_train, labels)
        X_input = vec.transform([description])
        proba = clf.predict_proba(X_input)[0]

        # Apply lightweight feedback bias
        bias = _feedback_bias(description)
        if bias:
            bias_vec = np.zeros_like(proba)
            for i, cls in enumerate(clf.classes_):
                bias_vec[i] = bias.get(cls, 0.0)
            if bias_vec.sum() > 0:
                bias_norm = bias_vec / bias_vec.sum()
                proba = 0.8 * proba + 0.2 * bias_norm

        idx = proba.argmax()
        return clf.classes_[idx], float(proba[idx])
    except Exception as e:
        logging.error(f"Error categorize with confidence: {e}")
        return "Other", 0.0


def suggest_category_with_uncertainty(description: str) -> Dict[str, any]:
    """Return suggestion plus an uncertainty flag for UI prompts."""
    cat, conf = categorize_expense_with_confidence(description)
    return {"category": cat, "confidence": conf, "uncertain": conf < 0.55}


def detect_subscriptions(data: pd.DataFrame) -> List[Dict[str, any]]:
    """Detect recurring vendor/amount patterns (approx monthly)."""
    try:
        if not _validate_dataframe(data, min_rows=3, required_columns=['date', 'amount', 'description']):
            return []
        df = parse_dates(data.copy(), "date")
        df["desc"] = df["description"].fillna("").str.lower().str.slice(0, 80)
        candidates = []
        for desc, grp in df.groupby("desc"):
            if len(grp) < 3:
                continue
            amt_mean = grp["amount"].mean()
            amt_std = grp["amount"].std()
            if amt_mean <= 0:
                continue
            if amt_std > 0.2 * amt_mean:
                continue
            dates = grp["date"].sort_values()
            deltas = dates.diff().dt.days.dropna()
            if deltas.empty:
                continue
            median_gap = deltas.median()
            if 25 <= median_gap <= 35:
                candidates.append({
                    "description": desc or "(unknown)",
                    "avg_amount": float(amt_mean),
                    "median_gap_days": float(median_gap),
                    "count": int(len(grp))
                })
        return candidates
    except Exception as e:
        logging.error(f"Error detecting subscriptions: {e}")
        return []


def vendor_insights(data: pd.DataFrame) -> List[Dict[str, any]]:
    """Return top vendors with growth info."""
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['date', 'amount', 'description']):
            return []
        df = parse_dates(data.copy(), "date")
        df["desc"] = df["description"].fillna("").str.lower().str.slice(0, 80)
        cutoff = df["date"].max() - pd.Timedelta(days=30)
        recent = df[df["date"] >= cutoff]
        prior = df[df["date"] < cutoff]
        recent_sum = recent.groupby("desc")["amount"].sum()
        prior_sum = prior.groupby("desc")["amount"].sum()
        rows = []
        for desc, total in recent_sum.sort_values(ascending=False).head(5).items():
            prev = prior_sum.get(desc, 0)
            growth = ((total - prev) / prev * 100) if prev > 0 else 999.0
            rows.append({
                "description": desc or "(unknown)",
                "recent_total": float(total),
                "prev_total": float(prev),
                "growth_pct": float(growth)
            })
        return rows
    except Exception as e:
        logging.error(f"Error building vendor insights: {e}")
        return []


def vendor_spike_alerts(data: pd.DataFrame, growth_threshold: float = 50.0) -> List[Dict[str, any]]:
    """Alert on vendors with large recent spikes."""
    alerts = []
    for v in vendor_insights(data):
        if v.get("prev_total", 0) > 0 and v.get("growth_pct", 0) >= growth_threshold:
            alerts.append(v)
    return alerts


def category_health_scores(data: pd.DataFrame) -> List[Dict[str, any]]:
    """Compute A–F grades per category based on recent vs average and variance."""
    try:
        if not _validate_dataframe(data, min_rows=3, required_columns=['date', 'amount', 'category']):
            return []
        df = parse_dates(data.copy(), "date")
        df.set_index("date", inplace=True)
        monthly = df.groupby("category").resample("M").sum()["amount"].reset_index()
        weekly = df.groupby("category").resample("W-MON").sum()["amount"].reset_index()
        scores = []
        for cat, grp in monthly.groupby("category"):
            if len(grp) < 2:
                continue
            grp = grp.sort_values("date")
            recent = grp.iloc[-1]["amount"]
            avg = grp["amount"].mean()
            std = grp["amount"].std() if len(grp) > 1 else 0
            ratio = recent / avg if avg > 0 else 1
            weekly_delta = None
            if cat in weekly["category"].unique():
                wgrp = weekly[weekly["category"] == cat].sort_values("date")
                if len(wgrp) >= 2:
                    weekly_delta = float(wgrp.iloc[-1]["amount"] - wgrp.iloc[-2]["amount"])
            if ratio <= 0.85:
                grade = "A"
            elif ratio <= 1.05:
                grade = "B"
            elif ratio <= 1.25:
                grade = "C"
            elif ratio <= 1.5:
                grade = "D"
            else:
                grade = "F"
            scores.append({
                "category": cat,
                "grade": grade,
                "recent": float(recent),
                "avg": float(avg),
                "std": float(std if not np.isnan(std) else 0),
                "weekly_delta": weekly_delta
            })
        return scores
    except Exception as e:
        logging.error(f"Error computing health scores: {e}")
        return []


def what_if_projection(data: pd.DataFrame, adjustments: Dict[str, float], income_delta: float = 0.0) -> Dict[str, float]:
    """Simple what-if: apply percentage cuts per category and income delta to monthly spend baseline."""
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['category', 'amount']):
            return {}
        monthly_total = data.groupby("category")["amount"].mean().sum()
        adjusted_total = 0.0
        per_cat = {}
        for cat, grp in data.groupby("category"):
            base = grp["amount"].mean()
            cut = adjustments.get(cat, 0.0)
            adj = base * max(0, 1 - cut)
            per_cat[cat] = adj
            adjusted_total += adj
        projected_balance = monthly_total - adjusted_total + income_delta
        return {"baseline": monthly_total, "projected": adjusted_total, "delta": monthly_total - adjusted_total, "income_delta": income_delta, "net": projected_balance, "per_category": per_cat}
    except Exception as e:
        logging.error(f"Error computing what-if projection: {e}")
        return {}


def goals_projection(data: pd.DataFrame, savings_goal: float, income: float = 0.0) -> Dict[str, float]:
    """Project month-end balance given a savings goal and optional income."""
    try:
        if savings_goal <= 0:
            return {}
        if not _validate_dataframe(data, min_rows=1, required_columns=['amount']):
            return {}
        monthly_spend = data.groupby(data["date"].dt.to_period("M"))['amount'].sum()
        baseline = monthly_spend.mean() if not monthly_spend.empty else data['amount'].mean()
        target_spend = max(baseline - savings_goal, baseline * 0.25)
        return {
            "baseline": float(baseline),
            "target_spend": float(target_spend),
            "projected_balance": float(income - target_spend)
        }
    except Exception as e:
        logging.error(f"Error computing goals projection: {e}")
        return {}


def cashflow_calendar(data: pd.DataFrame) -> List[Dict[str, any]]:
    """Highlight spike days (mean+1.5*std) and subscription hits."""
    try:
        if not _validate_dataframe(data, min_rows=3, required_columns=['date', 'amount']):
            return []
        df = parse_dates(data.copy(), "date")
        daily = df.groupby(df["date"].dt.date)["amount"].sum().reset_index(name="amount")
        mean = daily["amount"].mean()
        std = daily["amount"].std()
        threshold = mean + 1.5 * std if std and not np.isnan(std) else mean * 1.5
        spikes = daily[daily["amount"] >= threshold]
        events = [{"date": pd.to_datetime(r["date"]), "amount": float(r["amount"]), "type": "spike"} for _, r in spikes.iterrows()]
        # Rolling window to highlight risky low-balance windows (heavy short bursts)
        daily_sorted = daily.sort_values("date")
        daily_sorted["rolling3"] = daily_sorted["amount"].rolling(window=3, min_periods=1).sum()
        roll_threshold = (mean * 3) * 1.25 if mean else None
        if roll_threshold:
            risky = daily_sorted[daily_sorted["rolling3"] >= roll_threshold]
            for _, r in risky.iterrows():
                events.append({"date": pd.to_datetime(r["date"]), "amount": float(r["rolling3"]), "type": "risky_window"})
        # include subscription dates (approx monthly recurrences)
        subs = detect_subscriptions(data)
        for s in subs:
            events.append({"date": None, "amount": s.get("avg_amount", 0), "type": "subscription", "description": s.get("description", "")})
        return events
    except Exception as e:
        logging.error(f"Error building cashflow calendar: {e}")
        return []


def refresh_insights_bundle(data: pd.DataFrame) -> Dict[str, any]:
    """Batch-run insights for quick UI refresh."""
    return {
        "subscriptions": detect_subscriptions(data),
        "vendors": vendor_insights(data),
        "vendor_spikes": vendor_spike_alerts(data),
        "anomalies": detect_recent_anomalies(data),
        "health": category_health_scores(data),
    }


def personalized_budget_recommendation(data: pd.DataFrame) -> Dict[str, float]:
    """Legacy 90% of average monthly per category."""
    return goal_based_budget_recommendation(data, savings_goal=0.0)


def goal_based_budget_recommendation(data: pd.DataFrame, savings_goal: float = 0.0) -> Dict[str, float]:
    """
    Goal-aware budget caps per category to meet a monthly savings target.
    If savings_goal <= 0, fall back to a 10% trim.
    """
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['date', 'category', 'amount']):
            logging.error("Cannot provide recommendations: invalid data")
            return {}

        data = parse_dates(data, "date")
        data.set_index("date", inplace=True)
        monthly = data.groupby("category").resample("M").sum()["amount"].reset_index()
        if monthly.empty:
            logging.warning("No monthly data available for recommendations")
            return {}

        avg_by_cat = monthly.groupby("category")["amount"].mean()
        total_avg = avg_by_cat.sum()
        if total_avg <= 0:
            return {}

        if savings_goal <= 0:
            factor = 0.9
            recs = {cat: val * factor for cat, val in avg_by_cat.to_dict().items()}
            return recs

        target_total = max(total_avg - savings_goal, total_avg * 0.2)
        reduction = total_avg - target_total
        if reduction <= 0:
            return avg_by_cat.to_dict()

        # Proportional reduction with a 70% floor per category
        factor = target_total / total_avg
        recs = {}
        for cat, val in avg_by_cat.items():
            capped = max(val * 0.7, val * factor)
            recs[cat] = float(capped)

        logging.info(f"Generated goal-based budgets for {len(recs)} categories with target_total={target_total:.2f}")
        return recs
    except Exception as e:
        logging.error(f"Error in goal-based budget recommendation: {e}")
        return {}


def budget_levers(data: pd.DataFrame, savings_goal: float = 0.0) -> List[Dict[str, any]]:
    """Suggest per-category lever cuts and estimated monthly savings."""
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['date', 'category', 'amount']):
            return []
        data = parse_dates(data.copy(), "date")
        data.set_index("date", inplace=True)
        monthly = data.groupby("category").resample("M").sum()["amount"].reset_index()
        avg_by_cat = monthly.groupby("category")['amount'].mean()
        levers = []
        for cat, avg in avg_by_cat.items():
            for cut_pct in (0.05, 0.1, 0.15, 0.2):
                savings = float(avg * cut_pct)
                levers.append({
                    "category": cat,
                    "cut_pct": cut_pct,
                    "savings": savings,
                    "new_cap": float(avg * (1 - cut_pct))
                })
        levers.sort(key=lambda x: x["savings"], reverse=True)
        if savings_goal > 0:
            total = 0.0
            selected = []
            for lever in levers:
                if total >= savings_goal:
                    break
                selected.append(lever)
                total += lever["savings"]
            return selected
        return levers[:10]
    except Exception as e:
        logging.error(f"Error building budget levers: {e}")
        return []


def smart_expense_insights(data: pd.DataFrame) -> str:
    """
    Generate a summary of expense insights.
    
    Args:
        data: DataFrame with expense data
    
    Returns:
        Insights string
    """
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['amount']):
            return "No data available."
        
        total = data["amount"].sum()
        
        if "category" in data.columns:
            cat_sums = data.groupby("category")["amount"].sum()
            top_cat = cat_sums.idxmax() if not cat_sums.empty else "N/A"
        else:
            top_cat = "N/A"
        
        if "date" in data.columns:
            data_copy = parse_dates(data, "date")
            data_copy.set_index("date", inplace=True)
            monthly = data_copy.resample("M").sum()
            avg_monthly = monthly["amount"].mean() if not monthly.empty else 0
        else:
            avg_monthly = data["amount"].mean()
        
        return f"Total: {format_currency(total)}, Top: {top_cat}, Avg(Month): {format_currency(avg_monthly)}"
        
    except Exception as e:
        logging.error(f"Error generating insights: {e}")
        return "Error generating insights."


def spending_categories(data: pd.DataFrame) -> Dict[str, float]:
    """
    Categorize expenses into 'Must', 'Need', and 'Want' based on category mapping.
    
    Args:
        data: DataFrame with 'category' and 'amount' columns
    
    Returns:
        Dictionary of spending tier: total amount
    """
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['category', 'amount']):
            logging.error("Cannot categorize spending: invalid data")
            return {"Must": 0, "Need": 0, "Want": 0}
        
        mapping = {
            "Must": ["Housing", "Utilities", "Food", "Transport"],
            "Need": ["Healthcare", "Insurance", "Education"],
            "Want": ["Entertainment", "Shopping", "Other"]
        }
        cat_dict = {"Must": 0, "Need": 0, "Want": 0}
        
        for _, row in data.iterrows():
            cat = row["category"]
            try:
                amt = float(row["amount"])
                if np.isnan(amt) or np.isinf(amt):
                    continue
            except (ValueError, TypeError):
                continue
            
            if cat in mapping["Must"]:
                cat_dict["Must"] += amt
            elif cat in mapping["Need"]:
                cat_dict["Need"] += amt
            else:
                cat_dict["Want"] += amt
        
        return cat_dict
        
    except Exception as e:
        logging.error(f"Error in spending categories: {e}")
        return {"Must": 0, "Need": 0, "Want": 0}


def balance_trend(data: pd.DataFrame) -> Optional[pd.DataFrame]:
    """
    Calculate the cumulative expense trend over time.
    
    Args:
        data: DataFrame with 'date' and 'amount' columns
    
    Returns:
        DataFrame with cumulative trend, or None on error
    """
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['date', 'amount']):
            logging.error("Cannot calculate trend: invalid data")
            return None
        
        data = data.sort_values("date")
        data["cumulative"] = data["amount"].cumsum()
        return data[["date", "cumulative"]]
        
    except Exception as e:
        logging.error(f"Error calculating balance trend: {e}")
        return None


def compare_expenses(data: pd.DataFrame) -> str:
    """
    Compare expenses between the last two months with percentage change.
    
    Args:
        data: DataFrame with 'date' and 'amount' columns
    
    Returns:
        Comparison string
    """
    try:
        if not _validate_dataframe(data, min_rows=1, required_columns=['date', 'amount']):
            return "No data available for comparison."
        
        data = parse_dates(data, "date")
        data.set_index("date", inplace=True)
        monthly = data.resample("M").sum()
        
        if len(monthly) < 2:
            return "Not enough data for comparison."
        
        current = monthly.iloc[-1]["amount"]
        previous = monthly.iloc[-2]["amount"]
        
        if previous == 0:
            return "No expenses in the previous month to compare."
        
        change = ((current - previous) / previous) * 100
        suggestion = ("Great job! Your expenses decreased." if change < 0 
                    else "Your expenses increased. Consider reviewing your spending habits.")
        
        return (f"Current: {format_currency(current)}, Previous: {format_currency(previous)}, "
                f"Change: {change:.2f}%. {suggestion}")
        
    except Exception as e:
        logging.error(f"Error comparing expenses: {e}")
        return "Error comparing expenses."


def audit_receipt_fields(extracted: Dict[str, str]) -> List[Dict[str, any]]:
    """Flag low-confidence fields for user confirmation."""
    issues = []
    if not extracted:
        return [{"field": "all", "message": "No fields extracted", "confidence": 0.2}]
    amount = extracted.get("amount")
    if not amount:
        issues.append({"field": "amount", "message": "Amount missing", "confidence": 0.3})
    else:
        issues.append({"field": "amount", "message": "Looks plausible", "confidence": 0.8})
    date = extracted.get("date")
    if not date:
        issues.append({"field": "date", "message": "Date missing", "confidence": 0.25})
    else:
        issues.append({"field": "date", "message": "Check date format", "confidence": 0.65})
    desc = extracted.get("description")
    if not desc:
        issues.append({"field": "description", "message": "No description", "confidence": 0.3})
    else:
        issues.append({"field": "description", "message": "Trim if noisy", "confidence": 0.75})
    cat = extracted.get("category")
    if not cat:
        issues.append({"field": "category", "message": "No category inferred", "confidence": 0.35})
    else:
        issues.append({"field": "category", "message": "Verify category", "confidence": 0.7})
    return issues


def load_debts() -> List[Dict[str, any]]:
    store = _load_json_store(DEBT_STORE_FILE)
    debts = store.get("debts", []) if isinstance(store, dict) else []
    return debts if isinstance(debts, list) else []


def save_debts(debts: List[Dict[str, any]]) -> None:
    _save_json_store(DEBT_STORE_FILE, {"debts": debts})


def _order_debts(debts: List[Dict[str, any]], method: str) -> List[Dict[str, any]]:
    if method == "snowball":
        return sorted(debts, key=lambda d: d.get("balance", 0))
    return sorted(debts, key=lambda d: d.get("apr", 0), reverse=True)


def payoff_schedule(debts: List[Dict[str, any]], method: str = "avalanche", extra_payment: float = 0.0, max_months: int = 600) -> Dict[str, any]:
    """Compute payoff months and interest for avalanche or snowball."""
    try:
        if not debts:
            return {}
        work = [dict(d) for d in debts]
        month = 0
        total_interest = 0.0
        while work and month < max_months:
            month += 1
            ordered = _order_debts(work, method)
            extra = extra_payment
            next_work = []
            for idx, debt in enumerate(ordered):
                bal = float(debt.get("balance", 0))
                rate = float(debt.get("apr", 0)) / 100 / 12
                min_pay = float(debt.get("min_payment", 0))
                interest = bal * rate
                total_interest += interest
                bal += interest
                pay = min_pay
                if idx == 0 and extra > 0:
                    pay += extra
                    extra = 0
                bal = max(0.0, bal - pay)
                if bal > 0.01:
                    debt["balance"] = bal
                    next_work.append(debt)
            work = next_work
        return {"months": month, "total_interest": total_interest, "method": method}
    except Exception as e:
        logging.error(f"Error computing payoff schedule: {e}")
        return {}


def debt_helper_summary(debts: List[Dict[str, any]], extra_payment: float = 0.0) -> Dict[str, any]:
    """Return avalanche vs snowball comparison."""
    aval = payoff_schedule(debts, method="avalanche", extra_payment=extra_payment)
    snow = payoff_schedule(debts, method="snowball", extra_payment=extra_payment)
    return {"avalanche": aval, "snowball": snow}
