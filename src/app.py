"""
Smart Finance Assistant — Streamlit dashboard.
Run with: streamlit run src/app.py
"""

import os
import sys
from datetime import date

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import data_manager, analytics, forecast, advisor, charts, report

st.set_page_config(page_title="Smart Finance Assistant", page_icon="💰", layout="wide")

data_manager.init_db()

# ---------------------------------------------------------------------
# Auth gate — nothing below runs until someone is logged in
# ---------------------------------------------------------------------

if "user_id" not in st.session_state:
    st.session_state.user_id = None
    st.session_state.username = None

if st.session_state.user_id is None:
    st.title("💰 Smart Finance Assistant")
    st.caption("Log in or create an account. Each account has its own private transactions.")

    login_tab, signup_tab = st.tabs(["Log in", "Sign up"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            if st.form_submit_button("Log in"):
                user_id = data_manager.verify_user(username, password)
                if user_id is not None:
                    st.session_state.user_id = user_id
                    st.session_state.username = username.strip()
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")

    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username", key="signup_username")
            new_password = st.text_input("Choose a password", type="password", key="signup_password")
            confirm_password = st.text_input("Confirm password", type="password", key="signup_confirm")
            if st.form_submit_button("Create account"):
                if new_password != confirm_password:
                    st.error("Passwords don't match.")
                else:
                    try:
                        data_manager.create_user(new_username, new_password)
                        st.success("Account created — you can log in now.")
                    except ValueError as e:
                        st.error(str(e))

    st.stop()

# ---------------------------------------------------------------------
# Logged in — everything from here is scoped to st.session_state.user_id
# ---------------------------------------------------------------------

user_id = st.session_state.user_id

if "df" not in st.session_state:
    st.session_state.df = data_manager.load_data(user_id)

with st.sidebar:
    st.write(f"Logged in as **{st.session_state.username}**")
    if st.button("Log out"):
        st.session_state.user_id = None
        st.session_state.username = None
        st.session_state.pop("df", None)
        st.rerun()

    st.header("Add transaction")
    with st.form("add_transaction_form", clear_on_submit=True):
        txn_date = st.date_input("Date", value=date.today())
        txn_type = st.selectbox("Type", ["expense", "income"])
        category = st.text_input("Category", placeholder="e.g. Food, Rent, Salary")
        amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0)
        submitted = st.form_submit_button("Add")

        if submitted:
            try:
                st.session_state.df = data_manager.add_transaction(
                    user_id,
                    st.session_state.df,
                    date=txn_date.strftime("%Y-%m-%d"),
                    ttype=txn_type,
                    category=category,
                    amount=amount,
                )
                st.success("Transaction added.")
            except ValueError as e:
                st.error(str(e))

st.title("Smart Finance Assistant")
st.caption("Track income and expenses, see where your money goes, and get a simple next-month forecast.")

df = st.session_state.df

if df.empty:
    st.info("No transactions yet — add your first one from the sidebar.")
    st.stop()

# ---- Summary metrics ----
stats = analytics.summary(df)
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Income", f"₹{stats['total_income']:,.2f}")
col2.metric("Total Expense", f"₹{stats['total_expense']:,.2f}")
col3.metric("Savings", f"₹{stats['savings']:,.2f}")
col4.metric("Savings Rate", f"{stats['savings_rate']:.1f}%" if stats["savings_rate"] is not None else "—")

# ---- Charts ----
chart_col1, chart_col2 = st.columns(2)
breakdown = analytics.category_breakdown(df, "expense")
monthly = analytics.monthly_trend(df)

with chart_col1:
    st.pyplot(charts.category_pie(breakdown))

with chart_col2:
    st.pyplot(charts.monthly_trend_chart(monthly))

# ---- Forecast ----
st.subheader("Next-month expense forecast")
fc = forecast.forecast_next_month(monthly)
if not fc["available"]:
    st.info(fc["reason"])
else:
    st.metric("Predicted expense next month", f"₹{fc['predicted_expense']:,.2f}")
    if fc["low_confidence"]:
        st.caption(
            f"⚠️ Based on only {fc['months_used']} months of data (fit R² = {fc['r_squared']:.2f}) — "
            "treat this as a rough trend line, not a precise prediction."
        )
    else:
        st.caption(f"Based on {fc['months_used']} months of history (fit R² = {fc['r_squared']:.2f}).")

# ---- Advisor ----
st.subheader("Savings advisor")
st.caption("Rule-based guidance, not a machine learning model.")
for tip in advisor.get_tips(df):
    st.write(f"- {tip}")

# ---- Transactions table + PDF export ----
st.subheader("All transactions")
st.dataframe(df.sort_values("date", ascending=False), use_container_width=True)

if st.button("Generate PDF report"):
    reports_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data",
        "reports",
    )
    os.makedirs(reports_dir, exist_ok=True)
    output_path = os.path.join(reports_dir, f"SmartFinance_Report_{st.session_state.username}.pdf")
    report.generate_report(df, output_path)
    with open(output_path, "rb") as f:
        st.download_button("Download report", f, file_name="SmartFinance_Report.pdf")
