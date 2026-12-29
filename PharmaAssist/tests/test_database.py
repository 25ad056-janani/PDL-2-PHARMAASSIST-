import sqlite3

import pytest

from database import connect, init_db, query_one
from services import data_access
from services.validation import ApiError

TABLES = {"users", "patients", "medicines", "prescriptions", "formulary_plans",
          "formulary_entries", "adherence_records", "refill_records", "notifications",
          "prior_authorizations", "pharmacist_reviews", "inventory", "activity_logs"}


def test_all_tables_created_and_seeded_once(app):
    init_db(app)
    conn = connect(app.config["DATABASE"])
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert TABLES <= names
    assert conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 2
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO prescriptions (patient_id) VALUES (999)")
    conn.close()


def test_teammate_interfaces(app):
    with app.app_context():
        data_access.save_inventory_batch(1, "T-1", 0, "2030-01-01")
        data_access.save_inventory_batch(1, "T-1", 5, "2030-01-01")
        assert query_one("SELECT quantity FROM inventory WHERE batch_number='T-1'")["quantity"] == 5
        data_access.save_adherence_record(1, "2026-01-01", 2, 0)
        data_access.save_refill_record(1, "2030-01-01", 30)
        data_access.save_formulary_entry(1, 1, 2, 10, True)
        data_access.save_ocr_result(1, "Sample OCR text")
        auth_id = data_access.create_prior_authorization(1, 1, 1)
        data_access.decide_prior_authorization(auth_id, "approved")
        assert data_access.get_prior_authorizations(1)[0]["status"] == "approved"
        with pytest.raises(ApiError):
            data_access.save_adherence_record(1, "2026-01-02", 1, 2)
        with pytest.raises(ApiError):
            data_access.save_refill_record(999, "2030-01-01", 30)


def test_plan_and_review_interfaces(app):
    from routes import auth
    with app.app_context():
        assert data_access.create_formulary_plan("Plan B", "Fictional Co")
        assert len(data_access.get_formulary_plans()) == 2
        user = auth.create_user("Ph", "ph@example.com", "Testpass123", "pharmacist")
        review = data_access.create_review(1, 1)
        data_access.complete_review(review, user["id"], "Checked")
        with pytest.raises(ApiError):
            data_access.create_review(1, 2)
