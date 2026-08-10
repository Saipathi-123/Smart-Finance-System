"""
Rule-based savings advisor for Smart Finance Assistant.

Deliberately NOT called "AI" anywhere — it's a set of clear thresholds over
the summary stats, and it's more honest (and more defensible in an interview)
to label it that way than to dress simple conditionals up as AI.
"""

from typing import List

import pandas as pd

from . import analytics


def get_tips(df: pd.DataFrame) -> List[str]:
    stats = analytics.summary(df)
    tips = []

    if stats["total_income"] == 0:
        return ["Add some income transactions first to get personalized tips."]

    savings = stats["savings"]
    income = stats["total_income"]

    if savings < 0:
        tips.append("You're spending more than you earn — worth reviewing non-essential expenses.")
        breakdown = analytics.category_breakdown(df, "expense")
        if not breakdown.empty:
            top_cat, top_amt = breakdown.index[0], breakdown.iloc[0]
            tips.append(f"Your largest expense category is '{top_cat}' (₹{top_amt:,.2f}) — a good place to start.")
    elif savings < income * 0.10:
        tips.append("Savings rate is under 10%. Aiming for 10%+ each month builds a stronger cushion.")
    elif savings < income * 0.20:
        tips.append("Solid savings rate (10-20%). Consider directing the surplus toward an investment.")
    else:
        tips.append("Savings rate is 20%+ — that's a strong position. Worth exploring how to put the surplus to work.")

    return tips
