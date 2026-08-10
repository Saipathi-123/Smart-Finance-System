"""
Data layer for Smart Finance Assistant.
Handles user accounts and per-user transaction records, stored in a
shared SQLite database (data/finance.db) so multiple users can safely
use the same deployment without their data mixing.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

import bcrypt
import pandas as pd

COLUMNS = ["id", "date", "type", "category", "amount"]


def get_db_path() -> str:
    """Path to the SQLite database, relative to the project root."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "finance.db")


@contextmanager
def get_conn():
    conn = sqlite3.connect(get_db_path())
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they don't exist yet. Safe to call on every startup."""
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL
            )
            """
        )


# ---------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------

def create_user(username: str, password: str) -> None:
    """Register a new user. Raises ValueError if the username is taken or input is bad."""
    username = username.strip()
    if not username:
        raise ValueError("Username can't be empty.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, pw_hash, datetime.utcnow().isoformat()),
            )
    except sqlite3.IntegrityError:
        raise ValueError("That username is already taken.")


def verify_user(username: str, password: str) -> Optional[int]:
    """Return the user's id if the password is correct, else None."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
    if row is None:
        return None
    user_id, pw_hash = row
    if bcrypt.checkpw(password.encode("utf-8"), pw_hash.encode("utf-8")):
        return user_id
    return None


# ---------------------------------------------------------------------
# Transactions (all scoped to a user_id)
# ---------------------------------------------------------------------

def load_data(user_id: int) -> pd.DataFrame:
    """Load all transactions belonging to one user."""
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT id, date, type, category, amount FROM transactions WHERE user_id = ?",
            conn,
            params=(user_id,),
        )

    if df.empty:
        return pd.DataFrame(columns=COLUMNS)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount"])
    df = df[df["amount"] > 0]
    df["type"] = df["type"].str.lower().str.strip()
    df = df[df["type"].isin(["income", "expense"])]
    return df.reset_index(drop=True)


def add_transaction(user_id: int, df: pd.DataFrame, date: str, ttype: str, category: str, amount: float) -> pd.DataFrame:
    """Validate, persist, and return the updated dataframe for this user."""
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

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO transactions (user_id, date, type, category, amount) VALUES (?, ?, ?, ?, ?)",
            (user_id, parsed_date.strftime("%Y-%m-%d"), ttype, category, amount),
        )

    return load_data(user_id)


def delete_transaction(user_id: int, txn_id: int) -> pd.DataFrame:
    """Delete one transaction (only if it belongs to this user) and return the updated dataframe."""
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM transactions WHERE id = ? AND user_id = ?",
            (txn_id, user_id),
        )
    return load_data(user_id)
