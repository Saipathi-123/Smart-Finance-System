"""
Analytics layer for Smart Finance Assistant.
Pure functions over a transactions DataFrame — no I/O, easy to test.
"""

import pandas as pd


def summary(df: pd.DataFrame) -> dict:
    """Total income, total expense, savings, and savings rate."""
    if df.empty:
        return {"total_income": 0.0, "total_expense": 0.0, "savings": 0.0, "savings_rate": None}

    total_income = float(df.loc[df["type"] == "income", "amount"].sum())
    total_expense = float(df.loc[df["type"] == "expense", "amount"].sum())
    savings = total_income - total_expense
    savings_rate = (savings / total_income * 100) if total_income > 0 else None

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "savings": savings,
        "savings_rate": savings_rate,
    }


def category_breakdown(df: pd.DataFrame, txn_type: str = "expense") -> pd.Series:
    """Total amount per category for a given transaction type, sorted descending."""
    subset = df[df["type"] == txn_type]
    if subset.empty:
        return pd.Series(dtype=float)
    return subset.groupby("category")["amount"].sum().sort_values(ascending=False)


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly totals for income and expense, indexed by calendar month (YYYY-MM)."""
    if df.empty:
        return pd.DataFrame(columns=["income", "expense"])

    working = df.copy()
    working["month"] = working["date"].dt.to_period("M").astype(str)
    pivot = working.pivot_table(
        index="month", columns="type", values="amount", aggfunc="sum", fill_value=0
    )
    for col in ("income", "expense"):
        if col not in pivot.columns:
            pivot[col] = 0.0
    return pivot[["income", "expense"]].sort_index()
