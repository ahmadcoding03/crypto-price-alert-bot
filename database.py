import sqlite3
import threading
from config import DB_PATH

_local = threading.local()

def get_connection():
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(DB_PATH)
        _local.conn.row_factory = sqlite3.Row
    return _local.conn

def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            coin_id TEXT NOT NULL,
            coin_name TEXT NOT NULL,
            target_price REAL NOT NULL,
            direction TEXT NOT NULL CHECK(direction IN ('above', 'below')),
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    conn.commit()

def ensure_user(user_id, username=None):
    conn = get_connection()
    cur = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cur.fetchone()
    if not user:
        conn.execute(
            "INSERT INTO users (user_id, username) VALUES (?, ?)",
            (user_id, username),
        )
        conn.commit()
    elif username and user["username"] != username:
        conn.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
        conn.commit()

def add_alert(user_id, coin_id, coin_name, target_price, direction):
    conn = get_connection()
    conn.execute(
        "INSERT INTO alerts (user_id, coin_id, coin_name, target_price, direction) VALUES (?, ?, ?, ?, ?)",
        (user_id, coin_id, coin_name, target_price, direction),
    )
    conn.commit()

def get_user_alerts(user_id):
    conn = get_connection()
    cur = conn.execute(
        "SELECT * FROM alerts WHERE user_id = ? AND is_active = 1 ORDER BY created_at DESC",
        (user_id,),
    )
    return [dict(r) for r in cur.fetchall()]

def get_all_active_alerts():
    conn = get_connection()
    cur = conn.execute(
        "SELECT * FROM alerts WHERE is_active = 1 ORDER BY user_id"
    )
    return [dict(r) for r in cur.fetchall()]

def deactivate_alert(alert_id, user_id):
    conn = get_connection()
    conn.execute(
        "UPDATE alerts SET is_active = 0 WHERE id = ? AND user_id = ?",
        (alert_id, user_id),
    )
    conn.commit()
    return conn.total_changes > 0

def remove_alert(alert_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id))
    conn.commit()
    return conn.total_changes > 0
