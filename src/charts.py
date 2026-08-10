"""
Chart generation for Smart Finance Assistant.
Returns matplotlib Figure objects — used directly in Streamlit and saved to
PNG for embedding in the PDF report, so the two views always stay in sync.
"""

import matplotlib
matplotlib.use("Agg")  # headless-safe backend, no display required
import matplotlib.pyplot as plt
import pandas as pd


def category_pie(breakdown: pd.Series, title: str = "Expenses by Category"):
    fig, ax = plt.subplots(figsize=(5, 4))
    if breakdown.empty:
        ax.text(0.5, 0.5, "No data yet", ha="center", va="center")
        ax.axis("off")
        return fig

    ax.pie(breakdown.values, labels=breakdown.index, autopct="%1.0f%%", startangle=90)
    ax.set_title(title)
    fig.tight_layout()
    return fig


def monthly_trend_chart(monthly: pd.DataFrame, title: str = "Income vs Expense by Month"):
    fig, ax = plt.subplots(figsize=(6, 4))
    if monthly.empty:
        ax.text(0.5, 0.5, "No data yet", ha="center", va="center")
        ax.axis("off")
        return fig

    monthly.plot(kind="bar", ax=ax)
    ax.set_title(title)
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount (₹)")
    ax.legend(["Income", "Expense"])
    fig.tight_layout()
    return fig
