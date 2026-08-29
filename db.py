"""
Lightweight SQLite data layer (stdlib sqlite3 -- no ORM dependency,
so the project runs with nothing beyond Flask installed).
"""
import sqlite3
from datetime import datetime, timedelta

from flask import current_app, g


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS patient (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dentist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    specialty TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS slot (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dentist_id INTEGER NOT NULL REFERENCES dentist(id),
    start_time TEXT NOT NULL,
    is_booked INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS appointment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patient(id),
    slot_id INTEGER NOT NULL REFERENCES slot(id),
    reason TEXT,
    triage_level TEXT,
    status TEXT DEFAULT 'confirmed',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chat_session (
    id TEXT PRIMARY KEY,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chat_message (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES chat_session(id),
    role TEXT NOT NULL,           -- 'patient' | 'agent' | 'system'
    input_type TEXT,              -- 'voice' | 'text' | 'xray'
    content TEXT,
    triage_level TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
"""


def init_db(app):
    """Create schema + demo dentists/slots if the DB is empty."""
    with app.app_context():
        db = sqlite3.connect(app.config["DATABASE_PATH"])
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        db.commit()

        cur = db.execute("SELECT COUNT(*) AS c FROM dentist")
        if cur.fetchone()["c"] == 0:
            _seed_demo_data(db, app)
        db.close()


def _seed_demo_data(db: sqlite3.Connection, app):
    dentists = [
        ("Dr. Anjali Sharma", "General Dentistry"),
        ("Dr. Ramesh Gurung", "Oral Surgery"),
        ("Dr. Priya Karki", "Orthodontics"),
    ]
    dentist_ids = []
    for name, specialty in dentists:
        cur = db.execute(
            "INSERT INTO dentist (name, specialty) VALUES (?, ?)", (name, specialty)
        )
        dentist_ids.append(cur.lastrowid)

    open_hour = app.config["CLINIC_OPEN_HOUR"]
    close_hour = app.config["CLINIC_CLOSE_HOUR"]
    slot_len = app.config["SLOT_LENGTH_MINUTES"]

    today = datetime.now().replace(minute=0, second=0, microsecond=0)
    for day_offset in range(1, 8):  # next 7 days, starting tomorrow
        day = today + timedelta(days=day_offset)
        if day.weekday() == 6:  # skip Sunday
            continue
        for dentist_id in dentist_ids:
            t = day.replace(hour=open_hour)
            end = day.replace(hour=close_hour)
            while t < end:
                db.execute(
                    "INSERT INTO slot (dentist_id, start_time, is_booked) VALUES (?, ?, 0)",
                    (dentist_id, t.isoformat(timespec="minutes")),
                )
                t += timedelta(minutes=slot_len)
    db.commit()
