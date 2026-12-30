"""Blueprint. The host app must set app.config['PA_DB_PATH']."""
import re
from datetime import datetime, date
from flask import Blueprint, request, jsonify, g, current_app
from database import connect
from services import adherence_engine as ae, risk_engine, refill_engine, formulary_engine as fe, assistant

bp = Blueprint("pa", __name__, url_prefix="/api/adherence-formulary")

@bp.before_request
def open_db():
    g.db, g.now = connect(current_app.config["PA_DB_PATH"]), datetime.now().replace(microsecond=0)
    ae.sync(g.db, g.now)

@bp.teardown_request
def close_db(_):
    if "db" in g:
        g.db.close()

@bp.errorhandler(ValueError)
@bp.errorhandler(TypeError)
@bp.errorhandler(KeyError)
def bad(e):
    return jsonify(error=f"Invalid input: {e}"), 400

@bp.errorhandler(LookupError)
def missing(e):
    return jsonify(error=str(e)), 404

def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("JSON object required")
    return data

def exists(table, i):
    if not g.db.execute(f"SELECT 1 FROM {table} WHERE id=?", (i,)).fetchone():
        raise LookupError("Record not found")

@bp.get("/dashboard")
def dashboard():
    rows = ae.history(g.db)
    patients = []
    for p in g.db.execute("SELECT * FROM pa_patients").fetchall():
        mine = [r for r in rows if r["patient_id"] == p["id"]]
        patients.append({**dict(p), **ae.stats(mine), "risk": risk_engine.assess(mine, g.now)})
    return jsonify(overall=ae.stats(rows), patients=patients, refills=refill_engine.refills(g.db, g.now),
                   formulary=fe.report(g.db))

@bp.post("/patients")
def add_patient():
    name = str(body()["name"]).strip()
    if not name:
        raise ValueError("name required")
    i = g.db.execute("INSERT INTO pa_patients(name) VALUES(?)", (name,)).lastrowid
    g.db.commit()
    return jsonify(id=i), 201

@bp.post("/schedules")
def add_schedule():
    d = body()
    pid, med, dose = int(d["patient_id"]), str(d["medicine"]).strip(), str(d["dose"]).strip()
    times = sorted({t.strip() for t in str(d["times"]).split(",")})
    units, stock = float(d["units_per_dose"]), float(d["on_hand"])
    start = date.fromisoformat(d.get("start_date") or g.now.date().isoformat())
    end = date.fromisoformat(d["end_date"]) if d.get("end_date") else None
    if (not med or not dose or not all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t) for t in times)
            or not 0 < units < 1000 or not 0 <= stock < 100000 or start < g.now.date() or (end and end < start)):
        raise ValueError("check medicine, dose, times (HH:MM), quantities and dates (start cannot be past)")
    exists("pa_patients", pid)
    i = g.db.execute("INSERT INTO pa_schedules(patient_id,medicine,dose,times,start_date,end_date,units_per_dose,on_hand,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (pid, med, dose, ",".join(times), start.isoformat(), end and end.isoformat(), units, stock, g.now.isoformat())).lastrowid
    g.db.commit()
    ae.sync(g.db, g.now)
    return jsonify(id=i), 201

@bp.post("/doses/<int:dose_id>/taken")
def taken(dose_id):
    return jsonify(status=ae.record_taken(g.db, dose_id, g.now))

@bp.get("/patients/<int:pid>/report")
def report(pid):
    exists("pa_patients", pid)
    rows = ae.history(g.db, pid)
    period = request.args.get("period", "daily")
    if period not in ("daily", "weekly", "monthly"):
        raise ValueError("period")
    return jsonify(stats=ae.stats(rows), risk=risk_engine.assess(rows, g.now), summary=ae.summary(rows, period), history=rows[:100])

@bp.get("/reminders")
def reminders():
    current = refill_engine.reminders(g.db, ae.history(g.db), g.now)
    past = [dict(r) for r in g.db.execute("SELECT * FROM pa_reminders ORDER BY created_at DESC LIMIT 50")]
    return jsonify(current=current, history=past)

@bp.get("/medicines")
def medicines():
    return jsonify(fe.search(g.db, request.args.get("q", "")))

@bp.get("/compare")
def compare():
    return jsonify(fe.compare(g.db, [int(i) for i in request.args.get("ids", "").split(",")]))

@bp.get("/prior-auth")
def auth():
    return jsonify(fe.auth_list(g.db))

@bp.post("/prior-auth")
def add_auth():
    d = body()
    pid, mid = int(d["patient_id"]), int(d["medicine_id"])
    exists("pa_patients", pid)
    exists("pa_medicines", mid)
    i = g.db.execute("INSERT INTO pa_prior_auth(patient_id,medicine_id,updated_at) VALUES(?,?,?)", (pid, mid, g.now.isoformat())).lastrowid
    g.db.commit()
    return jsonify(id=i), 201

@bp.post("/prior-auth/<int:aid>/review")
def review(aid):
    d = body()
    fe.review(g.db, aid, d["status"], d["reviewer"], d.get("note", ""))
    return jsonify(ok=True)

@bp.post("/assistant")
def ask():
    d = body()
    return jsonify(answer=assistant.answer(g.db, str(d["question"]), int(d.get("patient_id") or 0), g.now))
