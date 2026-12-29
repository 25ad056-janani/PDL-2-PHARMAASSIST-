"""SQLite connection handling, schema, sample data and small query helpers."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'staff' CHECK (role IN ('admin','pharmacist','staff')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS formulary_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    provider TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_code TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    date_of_birth TEXT NOT NULL,
    gender TEXT NOT NULL CHECK (gender IN ('female','male','other')),
    phone TEXT,
    email TEXT UNIQUE COLLATE NOCASE,
    allergies TEXT,
    formulary_plan_id INTEGER REFERENCES formulary_plans(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL COLLATE NOCASE,
    generic_name TEXT NOT NULL,
    strength TEXT NOT NULL COLLATE NOCASE,
    form TEXT NOT NULL COLLATE NOCASE,
    manufacturer TEXT,
    unit_price REAL NOT NULL DEFAULT 0 CHECK (unit_price >= 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (name, strength, form)
);
CREATE TABLE IF NOT EXISTS prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    medicine_id INTEGER REFERENCES medicines(id) ON DELETE RESTRICT,
    dosage TEXT,
    frequency TEXT,
    start_date TEXT,
    end_date TEXT,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('pending_ocr','active','completed','cancelled')),
    upload_filename TEXT UNIQUE,
    ocr_text TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS formulary_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER NOT NULL REFERENCES formulary_plans(id) ON DELETE CASCADE,
    medicine_id INTEGER NOT NULL REFERENCES medicines(id) ON DELETE RESTRICT,
    tier INTEGER NOT NULL CHECK (tier BETWEEN 1 AND 5),
    copay REAL NOT NULL DEFAULT 0 CHECK (copay >= 0),
    requires_prior_auth INTEGER NOT NULL DEFAULT 0 CHECK (requires_prior_auth IN (0,1)),
    UNIQUE (plan_id, medicine_id)
);
CREATE TABLE IF NOT EXISTS adherence_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    record_date TEXT NOT NULL,
    scheduled_doses INTEGER NOT NULL CHECK (scheduled_doses > 0),
    taken_doses INTEGER NOT NULL CHECK (taken_doses BETWEEN 0 AND scheduled_doses),
    UNIQUE (prescription_id, record_date)
);
CREATE TABLE IF NOT EXISTS refill_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    due_date TEXT NOT NULL,
    refilled_date TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    UNIQUE (prescription_id, due_date)
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general'
        CHECK (category IN ('general','refill','adherence','expiry','review')),
    read_at TEXT,
    deleted_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS prior_authorizations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    medicine_id INTEGER NOT NULL REFERENCES medicines(id) ON DELETE RESTRICT,
    plan_id INTEGER NOT NULL REFERENCES formulary_plans(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','denied')),
    notes TEXT,
    requested_at TEXT NOT NULL DEFAULT (datetime('now')),
    decided_at TEXT
);
CREATE TABLE IF NOT EXISTS pharmacist_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    prescription_id INTEGER REFERENCES prescriptions(id) ON DELETE CASCADE,
    reviewer_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','completed')),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id INTEGER NOT NULL REFERENCES medicines(id) ON DELETE RESTRICT,
    batch_number TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
    expiry_date TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (medicine_id, batch_number)
);
CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    """One connection per request, closed automatically."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=()):
    return [dict(row) for row in get_db().execute(sql, params).fetchall()]


def query_one(sql, params=()):
    row = get_db().execute(sql, params).fetchone()
    return dict(row) if row else None


def execute(sql, params=()):
    """Run one write statement, commit it and return the cursor."""
    conn = get_db()
    with conn:
        return conn.execute(sql, params)


def insert(table, values):
    """Insert a dict. Table and column names must come from code, never from users."""
    columns = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    return execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})",
                   tuple(values.values())).lastrowid


def update(table, row_id, values, touch=False):
    """Update a row by id. Names must come from code, never from users."""
    sets = [f"{column} = ?" for column in values]
    if touch:
        sets.append("updated_at = datetime('now')")
    execute(f"UPDATE {table} SET {', '.join(sets)} WHERE id = ?",
            (*values.values(), row_id))


def log_activity(user_id, action, entity_type, entity_id=None):
    insert("activity_logs", {"user_id": user_id, "action": action,
                             "entity_type": entity_type, "entity_id": entity_id})


def init_db(app):
    """Create missing tables. Sample data is added only once, to an empty database."""
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    conn = connect(app.config["DATABASE"])
    try:
        conn.executescript(SCHEMA)
        if app.config["SEED_SAMPLE_DATA"] and conn.execute("PRAGMA user_version").fetchone()[0] == 0:
            with conn:
                if conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0 \
                        and conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0] == 0:
                    seed(conn)
                conn.execute("PRAGMA user_version = 1")
    finally:
        conn.close()


def seed(conn):
    """Entirely fictional demonstration data."""
    day = lambda offset: (date.today() + timedelta(days=offset)).isoformat()

    def add(sql, rows):
        conn.executemany(sql, rows)

    add("INSERT INTO formulary_plans (id, name, provider) VALUES (?,?,?)",
        [(1, "Sample Basic Plan", "Fictional Health Co")])
    add("INSERT INTO patients (id, patient_code, full_name, date_of_birth, gender, formulary_plan_id)"
        " VALUES (?,?,?,?,?,1)",
        [(1, "PA-0001", "Asha Demo", "1980-04-12", "female"),
         (2, "PA-0002", "Ravi Sample", "1967-11-03", "male")])
    add("INSERT INTO medicines (id, name, generic_name, strength, form, unit_price) VALUES (?,?,?,?,?,?)",
        [(1, "DemoMet", "Metformin", "500 mg", "tablet", 2.5),
         (2, "DemoStat", "Atorvastatin", "10 mg", "tablet", 6.0)])
    add("INSERT INTO prescriptions (id, patient_id, medicine_id, dosage, frequency, start_date)"
        " VALUES (?,?,?,?,?,?)",
        [(1, 1, 1, "1 tablet", "twice daily", day(-60)),
         (2, 2, 2, "1 tablet", "once daily", day(-45))])
    add("INSERT INTO formulary_entries (plan_id, medicine_id, tier, copay) VALUES (1,?,?,?)",
        [(1, 1, 20), (2, 2, 50)])
    add("INSERT INTO adherence_records (patient_id, prescription_id, record_date,"
        " scheduled_doses, taken_doses) VALUES (?,?,?,?,?)",
        [(1, 1, day(-2), 2, 2), (1, 1, day(-1), 2, 2),
         (2, 2, day(-2), 1, 0), (2, 2, day(-1), 1, 1)])
    add("INSERT INTO refill_records (prescription_id, due_date, quantity) VALUES (?,?,?)",
        [(1, day(3), 60), (2, day(20), 30)])
    add("INSERT INTO inventory (medicine_id, batch_number, quantity, expiry_date) VALUES (?,?,?,?)",
        [(1, "DEMO-A1", 200, day(365)), (2, "DEMO-B1", 8, day(45))])
    add("INSERT INTO pharmacist_reviews (patient_id, prescription_id) VALUES (?,?)", [(2, 2)])
