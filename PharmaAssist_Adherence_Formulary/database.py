"""SQLite access. All tables are prefixed pa_ to avoid clashing with the main backend."""
import sqlite3
from datetime import datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS pa_patients(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pa_schedules(id INTEGER PRIMARY KEY,
 patient_id INTEGER NOT NULL REFERENCES pa_patients(id), medicine TEXT NOT NULL, dose TEXT NOT NULL,
 times TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT, units_per_dose REAL NOT NULL,
 on_hand REAL NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pa_doses(id INTEGER PRIMARY KEY,
 schedule_id INTEGER NOT NULL REFERENCES pa_schedules(id), due_at TEXT NOT NULL, taken_at TEXT,
 status TEXT NOT NULL DEFAULT 'pending', UNIQUE(schedule_id, due_at));
CREATE TABLE IF NOT EXISTS pa_medicines(id INTEGER PRIMARY KEY, name TEXT, category TEXT, grp TEXT,
 cost REAL, covered INTEGER, tier INTEGER, available INTEGER, needs_pa INTEGER);
CREATE TABLE IF NOT EXISTS pa_prior_auth(id INTEGER PRIMARY KEY,
 patient_id INTEGER NOT NULL REFERENCES pa_patients(id),
 medicine_id INTEGER NOT NULL REFERENCES pa_medicines(id),
 status TEXT NOT NULL DEFAULT 'pending', note TEXT DEFAULT '', reviewer TEXT DEFAULT '', updated_at TEXT);
CREATE TABLE IF NOT EXISTS pa_reminders(key TEXT PRIMARY KEY, kind TEXT, patient_id INTEGER,
 message TEXT, created_at TEXT);
"""

def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db(path, seed=False):
    db = connect(path)
    db.executescript(SCHEMA)
    if seed and not db.execute("SELECT 1 FROM pa_patients").fetchone():
        _seed(db)
    db.commit()
    db.close()

def _seed(db):
    """FICTIONAL demo data only."""
    now = datetime.now().replace(second=0, microsecond=0)
    start = now - timedelta(days=30)
    meds = [("Demo-Statin A","Cholesterol","chol",4,1,1,1,0), ("Demo-Statin B","Cholesterol","chol",11,1,3,1,1),
            ("Demo-Glucose C","Diabetes","diab",3,1,1,1,0), ("Demo-Glucose D","Diabetes","diab",9,0,3,0,1),
            ("Demo-Pressure E","Blood pressure","bp",2.5,1,1,1,0), ("Demo-Pressure F","Blood pressure","bp",6,1,2,1,0)]
    db.executemany("INSERT INTO pa_medicines(name,category,grp,cost,covered,tier,available,needs_pa) VALUES(?,?,?,?,?,?,?,?)", meds)
    # name, medicine, times, on hand, every Nth dose missed
    people = [("Demo Patient One","Demo-Statin A","08:00",25,15), ("Demo Patient Two","Demo-Glucose C","08:00,20:00",10,4),
              ("Demo Patient Three","Demo-Pressure E","09:00",5,9)]
    for name, med, times, stock, nth in people:
        pid = db.execute("INSERT INTO pa_patients(name) VALUES(?)", (name,)).lastrowid
        sid = db.execute("INSERT INTO pa_schedules(patient_id,medicine,dose,times,start_date,units_per_dose,on_hand,created_at) VALUES(?,?,?,?,?,1,?,?)",
                         (pid, med, "1 tablet", times, start.date().isoformat(), stock, start.isoformat())).lastrowid
        i = 0
        for d in range(30, 0, -1):
            for t in times.split(","):
                i += 1
                due = datetime.fromisoformat(f"{(now - timedelta(days=d)).date()}T{t}")
                status = "missed" if i % nth == 0 else "delayed" if i % 7 == 0 else "taken"
                taken = None if status == "missed" else (due + timedelta(minutes=90 if status == "delayed" else 10)).isoformat()
                db.execute("INSERT INTO pa_doses(schedule_id,due_at,taken_at,status) VALUES(?,?,?,?)",
                           (sid, due.isoformat(), taken, status))
    db.execute("INSERT INTO pa_prior_auth(patient_id,medicine_id,updated_at) VALUES(1,2,?)", (now.isoformat(),))
