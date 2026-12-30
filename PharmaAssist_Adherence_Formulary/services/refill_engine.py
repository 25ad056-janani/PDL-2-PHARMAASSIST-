"""days_left = floor(on_hand / (units_per_dose * doses_per_day)); refill_by = run-out date - lead days.
Also builds reminders. Never suggests dose changes."""
from datetime import timedelta
import config

def estimate(on_hand, units, per_day, today):
    if on_hand < 0 or units <= 0 or per_day <= 0:
        raise ValueError("Invalid refill inputs")
    days = int(on_hand // (units * per_day))
    out = today + timedelta(days=days)
    return {"days_left": days, "runout": out.isoformat(), "low": days <= config.LOW_DAYS,
            "refill_by": max(today, out - timedelta(days=config.REFILL_LEAD_DAYS)).isoformat()}

def refills(db, now):
    rows = db.execute("SELECT s.*, p.name patient FROM pa_schedules s JOIN pa_patients p ON p.id=s.patient_id "
                      "WHERE end_date IS NULL OR end_date>=?", (now.date().isoformat(),))
    out = [{"patient_id": s["patient_id"], "patient": s["patient"], "medicine": s["medicine"], "schedule_id": s["id"],
            **estimate(s["on_hand"], s["units_per_dose"], len(s["times"].split(",")), now.date())} for s in rows]
    return sorted(out, key=lambda r: r["refill_by"])

def reminders(db, rows, now):
    """Upcoming (24 h), missed (last 24 h) and low-stock. Each is stored once in history."""
    lo, hi = (now - timedelta(hours=24)).isoformat(), (now + timedelta(hours=24)).isoformat()
    items = []
    for r in rows:
        kind = ("missed" if r["status"] == "missed" and r["due_at"] >= lo else
                "upcoming" if r["status"] == "pending" and r["due_at"] <= hi else None)
        if kind:
            items.append((f'{kind}:{r["id"]}', kind, r["patient_id"],
                          f'{r["patient"]}: {r["medicine"]} {kind}, due {r["due_at"][:16].replace("T", " ")}', r["id"]))
    for f in refills(db, now):
        if f["low"]:
            items.append((f'low:{f["schedule_id"]}:{f["runout"]}', "low", f["patient_id"],
                          f'{f["patient"]}: {f["medicine"]} has about {f["days_left"]} day(s) left', None))
    for i in items:
        db.execute("INSERT OR IGNORE INTO pa_reminders VALUES(?,?,?,?,?)", (*i[:4], now.isoformat()))
    db.commit()
    return [{"kind": i[1], "patient_id": i[2], "message": i[3], "dose_id": i[4]} for i in items]
