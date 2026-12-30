"""Formulary search, comparison, prior authorisation and report. Data is FICTIONAL."""
from datetime import datetime
STATUSES = ("pending", "approved", "denied", "more_info")

def search(db, q=""):
    like = f"%{q.strip()}%"
    return [dict(r) for r in db.execute("SELECT * FROM pa_medicines WHERE name LIKE ? OR category LIKE ? ORDER BY name", (like, like))]

def compare(db, ids):
    meds = [m for m in search(db) if m["id"] in ids]
    if len(set(ids)) < 2 or len(meds) != len(set(ids)):
        raise ValueError("Choose at least two valid medicines")
    cheapest = min(m["cost"] for m in meds)
    for m in meds:
        m["extra_cost"] = round(m["cost"] - cheapest, 2)
        m["same_group"] = [o["name"] for o in search(db) if o["grp"] == m["grp"] and o["id"] != m["id"]]
    return sorted(meds, key=lambda m: m["cost"])

def report(db):
    return [dict(r) for r in db.execute("SELECT category, COUNT(*) total, SUM(covered) covered, SUM(available) available, "
            "SUM(needs_pa) needs_pa, ROUND(AVG(cost),2) avg_cost FROM pa_medicines GROUP BY category")]

def auth_list(db):
    return [dict(r) for r in db.execute("SELECT a.*, p.name patient, m.name medicine FROM pa_prior_auth a "
            "JOIN pa_patients p ON p.id=a.patient_id JOIN pa_medicines m ON m.id=a.medicine_id ORDER BY a.id DESC")]

def review(db, auth_id, status, reviewer, note=""):
    if status not in STATUSES or not str(reviewer).strip():
        raise ValueError("Valid status and reviewer name required")
    cur = db.execute("UPDATE pa_prior_auth SET status=?, reviewer=?, note=?, updated_at=? WHERE id=?",
                     (status, str(reviewer).strip(), str(note), datetime.now().isoformat(), auth_id))
    if not cur.rowcount:
        raise LookupError("Request not found")
    db.commit()
