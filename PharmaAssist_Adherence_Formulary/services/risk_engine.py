"""Explainable adherence-risk indicator (NOT a clinical assessment), last 14 days.
High: adherence < 80%, or 3 missed doses in a row.
Medium: adherence < 90%, or the same time slot missed 3+ times.
Otherwise Low."""
from datetime import timedelta
from .adherence_engine import stats

def assess(rows, now):
    since = (now - timedelta(days=14)).isoformat()
    recent = sorted((r for r in rows if r["due_at"] >= since and r["status"] != "pending"), key=lambda r: r["due_at"])
    if not recent:
        return {"level": "Insufficient data", "reasons": []}
    pct, run, longest, slots = stats(recent)["adherence"], {}, 0, {}
    for r in recent:
        sid = r["schedule_id"]
        run[sid] = run.get(sid, 0) + 1 if r["status"] == "missed" else 0
        longest = max(longest, run[sid])
        if r["status"] == "missed":
            slot = f'{r["medicine"]} at {r["due_at"][11:16]}'
            slots[slot] = slots.get(slot, 0) + 1
    repeated = [f"{k} missed {n} times" for k, n in slots.items() if n >= 3]
    reasons = [f"14-day adherence {pct}%"] + repeated
    if longest >= 3:
        reasons.append(f"{longest} doses missed in a row")
    level = "High" if pct < 80 or longest >= 3 else "Medium" if pct < 90 or repeated else "Low"
    return {"level": level, "reasons": reasons}
