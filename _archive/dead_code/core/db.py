"""
MindLoom Database & Settings Manager
Parent controls, usage logs, এবং সেটিংস সংরক্ষণ করে।
"""

import sqlite3
import json
from datetime import datetime, date
from .config import BASE_DIR, ensure_directories

DB_PATH = BASE_DIR / "mindloom.sqlite3"

def get_conn():
    ensure_directories()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        event_type TEXT NOT NULL,
        payload TEXT
    );
    """)
    
    # ডিফল্ট সেটিংস
    defaults = {
        "daily_limit_minutes": "60",
        "allowed_subjects": "math,physics,chemistry,biology,bangla,english,history,civics,geography,economics,statistics,computer,music,science",
        "voice_allowed": "1",
        "ai_allowed": "1",
        "require_parent_approval": "0",
        "blocked_keywords": "",
        "parent_pin_hash": ""
    }
    
    for k, v in defaults.items():
        cur.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?, ?)", (k, v))
        
    conn.commit()
    conn.close()

def get_setting(key: str, default: str = "") -> str:
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_setting(key: str, value: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value))
    )
    conn.commit()
    conn.close()

def log_event(event_type: str, payload=None):
    conn = get_conn()
    if payload is not None and not isinstance(payload, str):
        payload = json.dumps(payload, ensure_ascii=False)
    
    conn.execute(
        "INSERT INTO events(ts, event_type, payload) VALUES(?, ?, ?)",
        (datetime.now().isoformat(timespec="seconds"), event_type, payload)
    )
    conn.commit()
    conn.close()