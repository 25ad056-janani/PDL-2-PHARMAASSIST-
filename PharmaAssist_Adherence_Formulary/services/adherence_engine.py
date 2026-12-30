"""Rules: adherence % = (taken + delayed) / (taken + delayed + missed) * 100.
Pending doses are excluded. With no resolved doses the result is None, not 0."""
from datetime import datetime, date, timedelta
import config

def classify(due, taken):
    return "taken" if taken - due <= timedelta(minutes=config.ON_TIME_MIN) else "delayed"

def sync(db, now):
    """Create due doses up to tomorrow and mark overdue pending ones as missed."""
    for s in db.execute("SELECT * FROM pa_schedules").fetchall():
        day = max(date.fromisoformat(s["start_date"]), now.date() - timedelta(days=30))
        last = now.date() + timedelta(days=1)
        if s["end_date"]:
            last = min(last, date.fromisoformat(s["end_date"]))
        while day <= last:
            for t in s["times"].split(","):
                due = f"{day}T{t}:00"
                if due >= s["created_at"]:
                    db.execute("INSERT OR IGNORE INTO pa_doses(schedule_id,due_at) VALUES(?,?)", (s["id"], due))
            day += timedelta(days=1)
    cutoff = (now - timedelta(minutes=config.MISSED_AFTER_MIN)).isoformat()
    db.execute("UPDATE pa_doses SET status='missed' WHERE status='pending' AND due_at<?", (cutoff,))
    db.commit()

def record_taken(db, dose_id, now):
    d = db.execute("SELECT * FROM pa_doses WHERE id=?", (dose_id,)).fetchone()
    if not d:
        raise LookupError("Dose not found")
    if d["taken_at"]:
        raise ValueError("Dose already recorded")
    due = datetime.fromisoformat(d["due_at"])
    if due - now > timedelta(minutes=config.ON_TIME_MIN):
        raise ValueError("Too early to record this dose")
    status = classify(due, now)
    db.execute("UPDATE pa_doses SET status=?, taken_at=? WHERE id=?", (status, now.isoformat(), dose_id))
    db.execute("UPDATE pa_schedules SET on_hand=MAX(0,on_hand-units_per_dose) WHERE id=?", (d["schedule_id"],))
    db.commit()
    return status

def history(db, patient_id=None):
    sql = ("SELECT d.*, s.medicine, s.patient_id, p.name patient FROM pa_doses d "
           "JOIN pa_schedules s ON s.id=d.schedule_id JOIN pa_patients p ON p.id=s.patient_id")
    args = ()
    if patient_id:
        sql, args = sql + " WHERE p.id=?", (patient_id,)
    return [dict(r) for r in db.execute(sql + " ORDER BY d.due_at DESC", args)]

def stats(rows):
    c = {k: sum(r["status"] == k for r in rows) for k in ("taken", "delayed", "missed")}
    total = sum(c.values())
    c["adherence"] = round(100 * (c["taken"] + c["delayed"]) / total, 1) if total else None
    return c

def summary(rows, period):
    def key(r):
        d = date.fromisoformat(r["due_at"][:10])
        if period == "weekly":
            y, w, _ = d.isocalendar()
            return f"{y}-W{w:02d}"
        return d.isoformat()[:7] if period == "monthly" else d.isoformat()
    groups = {}
    for r in rows:
        if r["status"] != "pending":
            groups.setdefault(key(r), []).append(r)
    return [{"period": k, **stats(v)} for k, v in sorted(groups.items())]
