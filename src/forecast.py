"""
Forecasting layer for Smart Finance Assistant.

Note on the original script: it regressed expense against the calendar month
number (1-12). That breaks across a year boundary — December (12) followed by
January (1) looks like a *drop* in month number, not the next step in time,
and "next_month = max(month) + 1" could produce an invalid value like 13.
This version regresses against a sequential period index instead, so it stays
correct no matter which calendar months the data actually spans.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

MIN_MONTHS_REQUIRED = 3


def forecast_next_month(monthly: pd.DataFrame) -> dict:
    """
    Forecast next month's total expense using linear regression over the
    available monthly history.

    `monthly` is expected to be the output of analytics.monthly_trend(),
    indexed by "YYYY-MM" strings, sorted chronologically.

    Returns a dict with the prediction and metadata the UI can use to show
    (or hide) an honest confidence caveat.
    """
    if monthly is None or monthly.empty or "expense" not in monthly.columns:
        return {"available": False, "reason": "No expense data yet."}

    n_months = len(monthly)
    if n_months < MIN_MONTHS_REQUIRED:
        return {
            "available": False,
            "reason": f"Need at least {MIN_MONTHS_REQUIRED} months of data "
                      f"for a reasonable forecast (have {n_months}).",
        }

    y = monthly["expense"].values.astype(float)
    X = np.arange(len(y)).reshape(-1, 1)  # sequential index, not calendar month

    model = LinearRegression()
    model.fit(X, y)

    next_index = np.array([[len(y)]])
    prediction = float(model.predict(next_index)[0])
    prediction = max(prediction, 0.0)  # a forecast can't sensibly be negative

    r_squared = float(model.score(X, y))

    return {
        "available": True,
        "predicted_expense": prediction,
        "months_used": n_months,
        "r_squared": r_squared,
        "low_confidence": n_months < 6 or r_squared < 0.3,
    }
