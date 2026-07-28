# Smart Finance Assistant

A personal finance tracker with a Streamlit dashboard: log income/expenses, see where money goes, and get a simple next-month expense forecast.

![Status](https://img.shields.io/badge/Status-Working-brightgreen)
![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red?logo=streamlit&logoColor=white)

## Overview

Started as a single-file CLI script; rebuilt as a modular Streamlit app with real charts, a proper (bug-fixed) forecasting model, and PDF export.

## Features

- Add income/expense transactions through a simple form
- Summary metrics: total income, total expense, savings, savings rate
- Category breakdown (pie chart) and monthly income-vs-expense trend (bar chart)
- Next-month expense forecast via linear regression over monthly history
- Rule-based savings advisor (explicitly labeled as rule-based, not ML)
- One-click PDF report export with embedded charts and a transaction table

## A real bug fixed during the rebuild

The original script forecasted expenses by regressing against the **calendar month number** (1–12). That breaks across a year boundary: December (12) followed by January (1) looks like the number went *down*, not forward in time, and "next month = max + 1" could even produce an invalid month like 13. This version regresses against a **sequential period index** instead, so the forecast stays correct regardless of which calendar months the data spans. Verified with a test case spanning Nov 2025 → Feb 2026.

## Project structure

```
smart-finance-assistant/
├── data/
│   └── finance.csv          # created automatically on first run
├── src/
│   ├── data_manager.py      # CSV I/O, validation
│   ├── analytics.py         # summary stats, breakdowns, monthly trend
│   ├── forecast.py          # linear regression forecast (bug-fixed)
│   ├── advisor.py           # rule-based savings tips
│   ├── charts.py            # matplotlib charts shared by dashboard + PDF
│   ├── report.py            # PDF report generation
│   └── app.py                # Streamlit entry point
├── requirements.txt
└── README.md
```

## Installation

```bash
git clone <your-repo-url>
cd smart-finance-assistant
pip install -r requirements.txt
```

## Usage

```bash
streamlit run src/app.py
```

Add a few transactions from the sidebar, then explore the dashboard, forecast, and PDF export.

## Limitations

- Forecast uses simple linear regression over aggregated monthly totals — a reasonable trend line with a handful of months of data, not a production-grade forecasting model. The dashboard flags predictions as low-confidence under 6 months of history or a poor model fit.
- Single-user, local CSV storage — no accounts, no database, no cloud sync.
- Savings advice is rule-based (fixed thresholds), not a trained model — labeled as such rather than oversold as "AI."

## Tech stack

Python · Pandas · NumPy · Scikit-learn (Linear Regression) · Streamlit · Matplotlib · fpdf2

## Author

**Sai Pathi**

[GitHub](https://github.com/saipathi-123) · [LinkedIn](https://www.linkedin.com/in/sai-pathi-3b615b358/)
