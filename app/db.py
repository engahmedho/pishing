import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash

DB_NAME = "app.db"


def get_conn():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # Users table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TEXT NOT NULL
    )
    """)

    # History table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        email TEXT NOT NULL,
        result TEXT NOT NULL,
        score REAL NOT NULL,
        details TEXT,
        created_at TEXT NOT NULL
    )
    """)

    # Create default admin if not exists
    cur.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    admin = cur.fetchone()

    if not admin:
        pw_hash = generate_password_hash("admin123")
        cur.execute("""
        INSERT INTO users (username, email, password_hash, role, created_at)
        VALUES (?, ?, ?, ?, ?)
        """, ("admin", "admin@example.com", pw_hash, "admin", str(datetime.now())))

    conn.commit()
    conn.close()


def clear_history(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM history WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# =========================
# USERS
# =========================

def create_user(username, email, password_hash, role="user"):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO users (username, email, password_hash, role, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (username, email, password_hash, role, str(datetime.now())))
    conn.commit()
    conn.close()


def get_user_by_username(username):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,)
    )
    user = cur.fetchone()
    conn.close()
    return user


# =========================
# HISTORY
# =========================

def add_record(user_id, email, result, score, details):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO history (user_id, email, result, score, details, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, email, result, score, str(details), str(datetime.now())))
    conn.commit()
    conn.close()


def fetch_latest(user_id, limit=50):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_stats(user_id):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ?", (user_id,))
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Phishing'", (user_id,))
    phishing = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Legitimate'", (user_id,))
    legitimate = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM history WHERE user_id = ? AND result = 'Suspicious'", (user_id,))
    suspicious = cur.fetchone()[0]

    conn.close()

    return {
        "total": total,
        "phishing": phishing,
        "legitimate": legitimate,
        "suspicious": suspicious
    }