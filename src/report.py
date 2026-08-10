"""
PDF report generation for Smart Finance Assistant.
Requires fpdf2 (`pip install fpdf2`) — imports as `fpdf`, same as the
classic fpdf package, but actively maintained and Unicode-friendlier.
"""

import os
import tempfile
from datetime import datetime

import pandas as pd
from fpdf import FPDF

from . import analytics, charts

# fpdf2's built-in core fonts (Helvetica, etc.) only support Latin-1/WinAnsi —
# not full Unicode. User-typed categories or future text could contain
# characters outside that range (smart quotes, em-dashes, emoji), which would
# crash the report the same way the em-dash in the old header did. This
# normalizes common punctuation to ASCII equivalents and safely drops
# anything else instead of raising.
_REPLACEMENTS = {
    "\u2014": "-",  # em dash
    "\u2013": "-",  # en dash
    "\u2018": "'", "\u2019": "'",  # smart single quotes
    "\u201c": '"', "\u201d": '"',  # smart double quotes
    "\u2192": "->",  # arrow
    "\u2022": "-",  # bullet
}


def _safe(text) -> str:
    text = str(text)
    for bad, good in _REPLACEMENTS.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class FinanceReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, "Smart Finance Assistant - Report", ln=True, align="C")
        self.set_font("Helvetica", "", 10)
        self.cell(0, 8, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True, align="C")
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def generate_report(df: pd.DataFrame, output_path: str) -> str:
    stats = analytics.summary(df)
    breakdown = analytics.category_breakdown(df, "expense")
    monthly = analytics.monthly_trend(df)

    pdf = FinanceReportPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Summary", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Total Income: Rs {stats['total_income']:.2f}", ln=True)
    pdf.cell(0, 7, f"Total Expense: Rs {stats['total_expense']:.2f}", ln=True)
    pdf.cell(0, 7, f"Savings: Rs {stats['savings']:.2f}", ln=True)
    if stats["savings_rate"] is not None:
        pdf.cell(0, 7, f"Savings Rate: {stats['savings_rate']:.1f}%", ln=True)
    pdf.ln(4)

    with tempfile.TemporaryDirectory() as tmp_dir:
        pie_path = os.path.join(tmp_dir, "pie.png")
        trend_path = os.path.join(tmp_dir, "trend.png")

        fig1 = charts.category_pie(breakdown)
        fig1.savefig(pie_path, dpi=150)

        fig2 = charts.monthly_trend_chart(monthly)
        fig2.savefig(trend_path, dpi=150)

        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Expense Breakdown", ln=True)
        pdf.image(pie_path, w=100)
        pdf.ln(4)

        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, "Monthly Trend", ln=True)
        pdf.image(trend_path, w=160)
        pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Recent Transactions", ln=True)
    pdf.set_font("Helvetica", "", 9)
    col_widths = [30, 22, 45, 30]
    headers = ["Date", "Type", "Category", "Amount (Rs)"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1)
    pdf.ln()

    for _, row in df.tail(15).iterrows():
        pdf.cell(col_widths[0], 6, str(row["date"].date()), border=1)
        pdf.cell(col_widths[1], 6, str(row["type"]), border=1)
        pdf.cell(col_widths[2], 6, _safe(row["category"])[:18], border=1)
        pdf.cell(col_widths[3], 6, f"{row['amount']:.2f}", border=1)
        pdf.ln()

    pdf.output(output_path)
    return output_path
