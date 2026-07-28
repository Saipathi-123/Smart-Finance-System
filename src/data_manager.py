"""
Data layer for Smart Finance Assistant.
Handles reading, writing, and validating transaction records stored in a CSV file.
"""

import os
from datetime import datetime

import pandas as pd

COLUMNS = ["date", "type", "category", "amount"]


def get_data_path() -> str:
    """Path to the CSV data file, relative to the project root."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "finance.csv")


def load_data() -> pd.DataFrame:
    """Load all transactions. Creates an empty file with headers if none exists."""
    path = get_data_path()
    if not os.path.exists(path):
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(path, index=False)
        return df

    df = pd.read_csv(path)
    if df.empty:
        return df

    # Keep only well-formed rows: valid ISO date and positive numeric amount.
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount"])
    df = df[df["amount"] > 0]
    df["type"] = df["type"].str.lower().str.strip()
    df = df[df["type"].isin(["income", "expense"])]
    return df.reset_index(drop=True)


def save_data(df: pd.DataFrame) -> None:
    path = get_data_path()
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False)


def add_transaction(df: pd.DataFrame, date: str, ttype: str, category: str, amount: float) -> pd.DataFrame:
    """Validate and append a single transaction. Raises ValueError on bad input."""
    if not date:
        date = datetime.today().strftime("%Y-%m-%d")
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")

    ttype = ttype.strip().lower()
    if ttype not in ("income", "expense"):
        raise ValueError("Type must be 'income' or 'expense'.")

    category = category.strip() or "Other"

    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number.")
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    new_row = pd.DataFrame(
        [[parsed_date, ttype, category, amount]], columns=COLUMNS
    )
    new_row["date"] = pd.to_datetime(new_row["date"])
    updated = pd.concat([df, new_row], ignore_index=True)
    updated["date"] = pd.to_datetime(updated["date"])  # concat can silently revert dtype to object
    save_data(updated)
    return updated
