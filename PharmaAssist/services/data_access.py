"""Functions for teammates' modules. Call them inside a Flask request or app context.

Gomathee: inventory and OCR. Harshi: adherence, refills, formulary, prior authorisation.
Invalid input raises ApiError, which Flask turns into a JSON error response.
"""
from database import execute, insert, query_all, query_one, update
from services import validation as v


def _require(table, row_id):
    row_id = v.positive_int(row_id) if row_id is not None else 0
    row = query_one(f"SELECT * FROM {table} WHERE id = ?", (row_id,))
    if not row:
        raise v.ApiError(f"No record {row_id} in {table}.", 404)
    return row


def _clean(values, rules):
    return v.validate(values, rules, required=tuple(rules))


def _count(value):
    if isinstance(value, int) and not isinstance(value, bool) and value == 0:
        return 0
    return v.positive_int(value)


# ---- shared reads ----
def get_patient(patient_id):
    return query_one("SELECT * FROM patients WHERE id = ?", (patient_id,))


def get_medicine(medicine_id):
    return query_one("SELECT * FROM medicines WHERE id = ?", (medicine_id,))


def get_prescriptions(patient_id=None, status=None):
    return query_all(
        "SELECT pr.*, m.name AS medicine_name, m.strength FROM prescriptions pr "
        "LEFT JOIN medicines m ON m.id = pr.medicine_id "
        "WHERE (? IS NULL OR pr.patient_id = ?) AND (? IS NULL OR pr.status = ?) ORDER BY pr.id",
        (patient_id, patient_id, status, status))


# ---- Gomathee: OCR and inventory ----
def save_ocr_result(prescription_id, ocr_text, medicine_id=None, dosage=None, frequency=None):
    """Store OCR output. The prescription stays pending_ocr until a person confirms it."""
    _require("prescriptions", prescription_id)
    values = _clean({"ocr_text": ocr_text}, {"ocr_text": v.text(10000)})
    if medicine_id is not None:
        values["medicine_id"] = _require("medicines", medicine_id)["id"]
    for key, value in (("dosage", dosage), ("frequency", frequency)):
        if value is not None:
            values[key] = v.text(100)(value)
    update("prescriptions", prescription_id, values)


def save_inventory_batch(medicine_id, batch_number, quantity, expiry_date, reorder_level=10):
    """Create a batch, or update it if the medicine already has that batch number."""
    _require("medicines", medicine_id)
    c = _clean({"batch_number": batch_number, "quantity": quantity,
                "expiry_date": expiry_date, "reorder_level": reorder_level},
               {"batch_number": v.text(50), "quantity": _count,
                "expiry_date": v.iso_date, "reorder_level": _count})
    execute("INSERT INTO inventory (medicine_id, batch_number, quantity, expiry_date, reorder_level)"
            " VALUES (?,?,?,?,?) ON CONFLICT (medicine_id, batch_number) DO UPDATE SET"
            " quantity = excluded.quantity, expiry_date = excluded.expiry_date,"
            " reorder_level = excluded.reorder_level, updated_at = datetime('now')",
            (medicine_id, c["batch_number"], c["quantity"], c["expiry_date"], c["reorder_level"]))


def get_inventory(medicine_id=None):
    return query_all(
        "SELECT i.*, m.name AS medicine_name, m.strength FROM inventory i "
        "JOIN medicines m ON m.id = i.medicine_id "
        "WHERE (? IS NULL OR i.medicine_id = ?) ORDER BY i.expiry_date", (medicine_id, medicine_id))


# ---- Harshi: adherence, refills, formulary, prior authorisation ----
def save_adherence_record(prescription_id, record_date, scheduled_doses, taken_doses):
    prescription = _require("prescriptions", prescription_id)
    c = _clean({"record_date": record_date, "scheduled": scheduled_doses, "taken": taken_doses},
               {"record_date": v.iso_date, "scheduled": v.positive_int, "taken": _count})
    if c["taken"] > c["scheduled"]:
        raise v.ApiError("taken_doses cannot exceed scheduled_doses.")
    execute("INSERT INTO adherence_records (patient_id, prescription_id, record_date,"
            " scheduled_doses, taken_doses) VALUES (?,?,?,?,?) "
            "ON CONFLICT (prescription_id, record_date) DO UPDATE SET"
            " scheduled_doses = excluded.scheduled_doses, taken_doses = excluded.taken_doses",
            (prescription["patient_id"], prescription_id, c["record_date"],
             c["scheduled"], c["taken"]))


def get_adherence_records(patient_id=None):
    return query_all(
        "SELECT a.*, p.full_name AS patient_name FROM adherence_records a "
        "JOIN patients p ON p.id = a.patient_id "
        "WHERE (? IS NULL OR a.patient_id = ?) ORDER BY a.record_date, a.id",
        (patient_id, patient_id))


def save_refill_record(prescription_id, due_date, quantity, refilled_date=None):
    _require("prescriptions", prescription_id)
    c = _clean({"due_date": due_date, "quantity": quantity},
               {"due_date": v.iso_date, "quantity": v.positive_int})
    if refilled_date:
        refilled_date = v.iso_date(refilled_date)
    execute("INSERT INTO refill_records (prescription_id, due_date, quantity, refilled_date)"
            " VALUES (?,?,?,?) ON CONFLICT (prescription_id, due_date) DO UPDATE SET"
            " quantity = excluded.quantity, refilled_date = excluded.refilled_date",
            (prescription_id, c["due_date"], c["quantity"], refilled_date))


def get_formulary_entries(plan_id):
    return query_all(
        "SELECT f.*, m.name AS medicine_name, m.generic_name, m.strength, m.unit_price "
        "FROM formulary_entries f JOIN medicines m ON m.id = f.medicine_id "
        "WHERE f.plan_id = ? ORDER BY f.tier, f.copay", (plan_id,))


def save_formulary_entry(plan_id, medicine_id, tier, copay, requires_prior_auth=False):
    _require("formulary_plans", plan_id)
    _require("medicines", medicine_id)
    c = _clean({"tier": tier, "copay": copay}, {"tier": v.positive_int, "copay": v.price})
    if c["tier"] > 5:
        raise v.ApiError("tier must be from 1 to 5.")
    execute("INSERT INTO formulary_entries (plan_id, medicine_id, tier, copay, requires_prior_auth)"
            " VALUES (?,?,?,?,?) ON CONFLICT (plan_id, medicine_id) DO UPDATE SET"
            " tier = excluded.tier, copay = excluded.copay,"
            " requires_prior_auth = excluded.requires_prior_auth",
            (plan_id, medicine_id, c["tier"], c["copay"], int(bool(requires_prior_auth))))


def create_prior_authorization(patient_id, medicine_id, plan_id, notes=None):
    _require("patients", patient_id)
    _require("medicines", medicine_id)
    _require("formulary_plans", plan_id)
    return insert("prior_authorizations", {
        "patient_id": patient_id, "medicine_id": medicine_id, "plan_id": plan_id,
        "notes": v.text(1000)(notes) if notes else None})


def decide_prior_authorization(authorization_id, status):
    _require("prior_authorizations", authorization_id)
    v.validate({"status": status}, {"status": v.choice("approved", "denied")}, required=("status",))
    execute("UPDATE prior_authorizations SET status = ?, decided_at = datetime('now') WHERE id = ?",
            (status, authorization_id))


def get_prior_authorizations(patient_id=None):
    return query_all("SELECT * FROM prior_authorizations WHERE (? IS NULL OR patient_id = ?)"
                     " ORDER BY id", (patient_id, patient_id))


def create_formulary_plan(name, provider):
    c = _clean({"name": name, "provider": provider}, {"name": v.text(100), "provider": v.text(100)})
    return insert("formulary_plans", c)


def get_formulary_plans():
    return query_all("SELECT * FROM formulary_plans ORDER BY name")


# ---- pharmacist reviews ----
def create_review(patient_id, prescription_id=None, notes=None):
    _require("patients", patient_id)
    if prescription_id is not None:
        if _require("prescriptions", prescription_id)["patient_id"] != int(patient_id):
            raise v.ApiError("That prescription belongs to a different patient.")
    return insert("pharmacist_reviews", {
        "patient_id": patient_id, "prescription_id": prescription_id,
        "notes": v.text(1000)(notes) if notes else None})


def complete_review(review_id, reviewer_id, notes=None):
    _require("pharmacist_reviews", review_id)
    if _require("users", reviewer_id)["role"] not in ("pharmacist", "admin"):
        raise v.ApiError("Only a pharmacist or admin can complete a review.", 403)
    execute("UPDATE pharmacist_reviews SET status = 'completed', reviewer_id = ?,"
            " notes = COALESCE(?, notes), reviewed_at = datetime('now') WHERE id = ?",
            (reviewer_id, v.text(1000)(notes) if notes else None, review_id))
