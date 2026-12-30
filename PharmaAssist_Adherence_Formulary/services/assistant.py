"""Keyword-rule assistant answering only from module data. No clinical advice."""
import re
from . import adherence_engine as ae, refill_engine as re_, formulary_engine as fe

def answer(db, question, patient_id, now):
    q = question.lower()
    if re.search(r"should|stop|double|skip|change|increase|decrease|side effect|safe", q):
        return "I can't give clinical advice. Please ask your pharmacist or doctor."
    meds = [m for m in fe.search(db) if m["name"].lower() in q]
    if meds or re.search(r"formulary|compare|available|availability|cost|covered", q):
        meds = meds or fe.search(db)
        return "Sample (fictional) formulary: " + "; ".join(
            f'{m["name"]}: cost {m["cost"]}, {"covered" if m["covered"] else "not covered"}, '
            f'{"available" if m["available"] else "unavailable"}' for m in meds)
    if not patient_id:
        return "Please select a patient first."
    rows = ae.history(db, patient_id)
    if re.search(r"refill|stock|left", q):
        return "; ".join(f'{r["medicine"]}: {r["days_left"]} day(s) left, refill by {r["refill_by"]}'
                         for r in re_.refills(db, now) if r["patient_id"] == patient_id) or "No active schedules."
    if re.search(r"remind|upcoming|next", q):
        nxt = sorted(r["due_at"] for r in rows if r["status"] == "pending" and r["due_at"] >= now.isoformat())
        return f'Next scheduled dose: {nxt[0][:16].replace("T", " ")}.' if nxt else "No upcoming doses."
    if "miss" in q:
        m = [r for r in rows if r["status"] == "missed"]
        return f"{len(m)} missed dose(s). Latest: " + ", ".join(r["due_at"][:16].replace("T", " ") for r in m[:5]) if m else "No missed doses."
    if re.search(r"adheren|history|taken", q):
        s = ae.stats(rows)
        return f'Adherence {s["adherence"] if s["adherence"] is not None else "n/a"}%: {s["taken"]} on time, {s["delayed"]} delayed, {s["missed"]} missed.'
    return "Ask about adherence, missed doses, reminders, refills or the formulary."
