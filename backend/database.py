import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT,
                hashed_password TEXT NOT NULL,
                is_verified INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                hashed_password TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                date TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                user_id INTEGER NOT NULL DEFAULT 1,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                PRIMARY KEY (user_id, category)
            )
        """)
        # migrate: add user_id column if it doesn't exist yet
        try:
            conn.execute("ALTER TABLE expenses ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE budgets ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE users ADD COLUMN phone TEXT")
        except Exception:
            pass
        try:
            conn.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER NOT NULL DEFAULT 0")
        except Exception:
            pass
        conn.commit()


# ── Users ─────────────────────────────────────────────────────

def create_user(username: str, email: str, hashed_password: str, phone: str = None) -> dict:
    with get_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users (username, email, hashed_password, phone, is_verified) VALUES (?, ?, ?, ?, ?)",
                (username, email, hashed_password, phone, 1 if phone else 0)
            )
            conn.commit()
            return {"id": cur.lastrowid, "username": username, "email": email, "phone": phone}
        except Exception:
            return None


def save_pending(username: str, email: str, phone: str, hashed_password: str) -> int:
    with get_conn() as conn:
        conn.execute("DELETE FROM pending_registrations WHERE email=? OR phone=?", (email, phone))
        cur = conn.execute(
            "INSERT INTO pending_registrations (username, email, phone, hashed_password) VALUES (?, ?, ?, ?)",
            (username, email, phone, hashed_password)
        )
        conn.commit()
        return cur.lastrowid


def get_pending(phone: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM pending_registrations WHERE phone=? ORDER BY created_at DESC LIMIT 1", (phone,)
        ).fetchone()
        return dict(row) if row else None


def delete_pending(phone: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM pending_registrations WHERE phone=?", (phone,))
        conn.commit()


def get_user_by_phone(phone: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
        return dict(row) if row else None


def get_user_by_username(username: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_email(email: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        return dict(row) if row else None


def add_expense(description: str, amount: float, category: str, date: str, user_id: int = 1) -> dict:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (user_id, description, amount, category, date) VALUES (?, ?, ?, ?, ?)",
            (user_id, description, amount, category, date)
        )
        conn.commit()
        return {"id": cur.lastrowid, "description": description, "amount": amount, "category": category, "date": date}


def get_all_expenses(user_id: int = 1) -> list:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]


def delete_expense(expense_id: int, user_id: int = 1):
    with get_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (expense_id, user_id))
        conn.commit()


def get_summary(user_id: int = 1) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT category, SUM(amount) as total FROM expenses WHERE user_id=? GROUP BY category", (user_id,)
        ).fetchall()
        total = conn.execute("SELECT SUM(amount) as t FROM expenses WHERE user_id=?", (user_id,)).fetchone()["t"] or 0
        return {
            "by_category": {r["category"]: round(r["total"], 2) for r in rows},
            "total": round(total, 2)
        }


def get_monthly_spending(user_id: int = 1) -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT strftime('%Y-%m', date) as month, SUM(amount) as total
            FROM expenses WHERE user_id=?
            GROUP BY month ORDER BY month DESC LIMIT 6
        """, (user_id,)).fetchall()
        return [{"month": r["month"], "total": round(r["total"], 2)} for r in reversed(rows)]


def get_budgets(user_id: int = 1) -> dict:
    with get_conn() as conn:
        rows = conn.execute("SELECT category, amount FROM budgets WHERE user_id=?", (user_id,)).fetchall()
        return {r["category"]: r["amount"] for r in rows}


def set_budget(category: str, amount: float, user_id: int = 1):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO budgets (user_id, category, amount) VALUES (?, ?, ?) ON CONFLICT(user_id, category) DO UPDATE SET amount=excluded.amount",
            (user_id, category, amount)
        )
        conn.commit()


def get_current_month_spending(user_id: int = 1) -> dict:
    import datetime
    month = datetime.date.today().strftime("%Y-%m")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT category, SUM(amount) as total FROM expenses WHERE user_id=? AND strftime('%Y-%m', date)=? GROUP BY category",
            (user_id, month)
        ).fetchall()
        return {r["category"]: round(r["total"], 2) for r in rows}


def get_amounts_by_category(category: str, user_id: int = 1) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT amount FROM expenses WHERE category=? AND user_id=?", (category, user_id)
        ).fetchall()
        return [r["amount"] for r in rows]


def get_all_expenses_csv(user_id: int = 1) -> str:
    rows = get_all_expenses(user_id)
    lines = ["Date,Description,Category,Amount"]
    for r in rows:
        lines.append(f'{r["date"]},"{r["description"]}",{r["category"]},{r["amount"]}')
    return "\n".join(lines)
