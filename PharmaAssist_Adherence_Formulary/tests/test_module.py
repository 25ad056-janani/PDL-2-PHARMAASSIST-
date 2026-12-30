import os, sys, tempfile, unittest
from datetime import datetime, date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app
from services import adherence_engine as ae, refill_engine, risk_engine

API = "/api/adherence-formulary"
NOW = datetime(2026, 6, 15, 12)
def row(status, days=1):
    return {"status": status, "due_at": (NOW - timedelta(days=days)).isoformat(), "schedule_id": 1, "medicine": "X"}

class Rules(unittest.TestCase):
    def test_adherence(self):
        s = ae.stats([row("taken"), row("delayed"), row("missed"), row("missed"), row("pending")])
        self.assertEqual(s["adherence"], 50.0)
        self.assertIsNone(ae.stats([])["adherence"])
    def test_classify_boundary(self):
        self.assertEqual(ae.classify(NOW, NOW + timedelta(minutes=60)), "taken")
        self.assertEqual(ae.classify(NOW, NOW + timedelta(minutes=61)), "delayed")
    def test_refill(self):
        r = refill_engine.estimate(21, 1, 2, date(2026, 6, 15))
        self.assertEqual((r["days_left"], r["runout"], r["low"]), (10, "2026-06-25", False))
        self.assertRaises(ValueError, refill_engine.estimate, 5, 0, 1, date.today())
    def test_risk(self):
        self.assertEqual(risk_engine.assess([row("missed", d) for d in (1, 2, 3)], NOW)["level"], "High")
        self.assertEqual(risk_engine.assess([row("taken")], NOW)["level"], "Low")

class Api(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "t.db")
        self.c = create_app(self.path).test_client()
    def tearDown(self):
        self.tmp.cleanup()
    def test_dashboard_matches_reports(self):
        d = self.c.get(API + "/dashboard").json
        for k in ("taken", "delayed", "missed"):
            self.assertEqual(d["overall"][k], sum(p[k] for p in d["patients"]))
    def test_compare(self):
        self.assertEqual(self.c.get(API + "/compare?ids=2,1").json[1]["extra_cost"], 7)
        self.assertEqual(self.c.get(API + "/compare?ids=1").status_code, 400)
    def test_invalid(self):
        self.assertEqual(self.c.post(API + "/schedules", json={}).status_code, 400)
        self.assertEqual(self.c.post(API + "/doses/99999/taken").status_code, 404)
        self.assertEqual(self.c.get(API + "/patients/99/report").status_code, 404)
    def test_dose_states_and_notifications(self):
        from database import connect
        db = connect(self.path)
        now = datetime.now().replace(microsecond=0)
        add = lambda mins: db.execute("INSERT INTO pa_doses(schedule_id,due_at) VALUES(1,?)", ((now - timedelta(minutes=mins)).isoformat(),)).lastrowid
        on_time, late, gone = add(5), add(120), add(300)
        ae.sync(db, now)
        self.assertEqual(ae.record_taken(db, on_time, now), "taken")
        self.assertEqual(ae.record_taken(db, late, now), "delayed")
        self.assertRaises(ValueError, ae.record_taken, db, late, now)
        kinds = [r["message"] for r in refill_engine.reminders(db, ae.history(db), now) if r["kind"] == "missed"]
        self.assertTrue(kinds)
        self.assertEqual(db.execute("SELECT status FROM pa_doses WHERE id=?", (gone,)).fetchone()[0], "missed")
        db.close()
    def test_assistant_refuses_advice(self):
        a = self.c.post(API + "/assistant", json={"question": "Should I double my dose?"}).json["answer"]
        self.assertIn("clinical advice", a)

if __name__ == "__main__":
    unittest.main()
