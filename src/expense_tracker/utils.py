"""
utils.py

Common utility functions for data preprocessing and handling.
"""

import pandas as pd


def parse_dates(df: pd.DataFrame, column: str = "date") -> pd.DataFrame:
    """
    Convert a specified column of the DataFrame to datetime format.
    """
    if column not in df.columns:
        print(f"Warning: Column '{column}' not found in DataFrame.")
        return df

    def try_parse(date_str):
        if pd.isnull(date_str) or str(date_str).strip() == "":
            return pd.NaT
        if isinstance(date_str, str) and len(date_str) == 10:
            parts = date_str.split("-")
            try:
                if int(parts[0]) > 31:
                    return pd.to_datetime(date_str, format="%Y-%m-%d", errors="coerce")
                return pd.to_datetime(date_str, format="%d-%m-%Y", errors="coerce")
            except ValueError:
                return pd.to_datetime(date_str, errors="coerce")
        return pd.to_datetime(date_str, errors="coerce")

    # Work on a copy so the caller's DataFrame is never changed behind its back
    df = df.copy()
    df[column] = df[column].apply(try_parse)

    # Remove rows where date parsing failed
    return df.dropna(subset=[column])


def convert_currency(value) -> str:
    """
    Convert a numeric value to Indian Rupee (₹) formatted string.
    """
    try:
        value = float(str(value).replace(",", "").strip())
        return f"₹{value:,.2f}"
    except ValueError:
        return "Invalid Amount"
