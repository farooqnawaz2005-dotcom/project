import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("expenses.db")

def connect_db():
    """Open a connection to the project's SQLite database."""
    return sqlite3.connect(DB_PATH)

def init_db():
    """Create the expenses table if it does not already exist."""
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL CHECK(amount > 0),
                category TEXT NOT NULL,
                spent_on TEXT NOT NULL,
                description TEXT DEFAULT ''
            )
        """)

def add_expense(amount, category, spent_on, description=""):
    with connect_db() as conn:
        conn.execute(
            "INSERT INTO expenses (amount, category, spent_on, description) VALUES (?, ?, ?, ?)",
            (float(amount), category, spent_on, description)
        )

def get_expenses():
    with connect_db() as conn:
        return conn.execute(
            "SELECT id, amount, category, spent_on, description FROM expenses ORDER BY spent_on DESC, id DESC"
        ).fetchall()

def update_expense(expense_id, amount, category, spent_on, description=""):
    with connect_db() as conn:
        conn.execute(
            "UPDATE expenses SET amount=?, category=?, spent_on=?, description=? WHERE id=?",
            (float(amount), category, spent_on, description, int(expense_id))
        )

def delete_expense(expense_id):
    with connect_db() as conn:
        conn.execute("DELETE FROM expenses WHERE id=?", (int(expense_id),))

def get_summary():
    with connect_db() as conn:
        return conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM expenses"
        ).fetchone()
