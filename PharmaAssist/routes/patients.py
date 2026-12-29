"""Patient CRUD, search, profile, medication history and prescriptions."""
from flask import Blueprint, jsonify, request, send_file

from database import execute, insert, log_activity, query_all, query_one, update
from routes.auth import current_user, login_required, role_required
from services import data_access, storage
from services import validation as v

bp = Blueprint("patients", __name__, url_prefix="/api")

RULES = {"patient_code": v.text(20), "full_name": v.text(100), "date_of_birth": v.birth_date,
         "gender": v.choice("female", "male", "other"), "phone": v.text(20), "email": v.email,
         "allergies": v.text(500), "formulary_plan_id": v.positive_int}
REQUIRED = ("patient_code", "full_name", "date_of_birth", "gender")

PRESCRIPTION_RULES = {"medicine_id": v.positive_int, "dosage": v.text(100),
                      "frequency": v.text(100), "start_date": v.iso_date, "end_date": v.iso_date,
                      "status": v.choice("pending_ocr", "active", "completed", "cancelled")}


def find(table, row_id, label):
    row = query_one(f"SELECT * FROM {table} WHERE id = ?", (v.check_id(row_id),))
    if not row:
        raise v.ApiError(f"{label} not found.", 404)
    return row


def check_references(values, patient_id=None):
    plan = values.get("formulary_plan_id")
    if plan and not query_one("SELECT id FROM formulary_plans WHERE id = ?", (plan,)):
        raise v.ApiError("Validation failed.", 400, {"formulary_plan_id": "does not exist"})
    for column in ("patient_code", "email"):
        if values.get(column) and query_one(
                f"SELECT id FROM patients WHERE {column} = ? AND id IS NOT ?",
                (values[column], patient_id)):
            raise v.ApiError(f"A patient with this {column} already exists.", 409)


@bp.get("/patients")
@login_required
def search_patients():
    term = v.like_pattern(request.args.get("q", "").strip()[:100])
    limit, offset = v.page_args()
    where = "WHERE full_name LIKE ? ESCAPE '\\' OR patient_code LIKE ? ESCAPE '\\'"
    total = query_one(f"SELECT COUNT(*) AS n FROM patients {where}", (term, term))["n"]
    rows = query_all(f"SELECT * FROM patients {where} ORDER BY full_name, id LIMIT ? OFFSET ?",
                     (term, term, limit, offset))
    return jsonify(patients=rows, total=total, limit=limit, offset=offset)


@bp.post("/patients")
@login_required
def create_patient():
    values = v.validate(v.request_data(), RULES, REQUIRED)
    check_references(values)
    patient_id = insert("patients", values)
    log_activity(current_user()["id"], "created", "patient", patient_id)
    return jsonify(patient=find("patients", patient_id, "Patient")), 201


@bp.get("/patients/<int:patient_id>")
@login_required
def get_patient(patient_id):
    return jsonify(patient=find("patients", patient_id, "Patient"))


@bp.route("/patients/<int:patient_id>", methods=["PUT", "PATCH"])
@login_required
def update_patient(patient_id):
    find("patients", patient_id, "Patient")
    values = v.validate(v.request_data(), RULES, REQUIRED, partial=True)
    check_references(values, patient_id)
    update("patients", patient_id, values, touch=True)
    log_activity(current_user()["id"], "updated", "patient", patient_id)
    return jsonify(patient=find("patients", patient_id, "Patient"))


@bp.delete("/patients/<int:patient_id>")
@role_required("admin", "pharmacist")
def delete_patient(patient_id):
    find("patients", patient_id, "Patient")
    files = [p["upload_filename"] for p in data_access.get_prescriptions(patient_id)]
    execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    for filename in files:
        storage.delete_upload(filename)
    log_activity(current_user()["id"], "deleted", "patient", patient_id)
    return jsonify(message="Patient and related records deleted.")


@bp.get("/patients/<int:patient_id>/profile")
@login_required
def profile(patient_id):
    patient = find("patients", patient_id, "Patient")
    return jsonify(
        patient=patient,
        prescriptions=data_access.get_prescriptions(patient_id),
        adherence_records=data_access.get_adherence_records(patient_id),
        prior_authorizations=data_access.get_prior_authorizations(patient_id),
        reviews=query_all("SELECT * FROM pharmacist_reviews WHERE patient_id = ?", (patient_id,)))


@bp.get("/patients/<int:patient_id>/medication-history")
@login_required
def medication_history(patient_id):
    find("patients", patient_id, "Patient")
    history = data_access.get_prescriptions(patient_id)
    for item in history:
        item["refills"] = query_all(
            "SELECT * FROM refill_records WHERE prescription_id = ? ORDER BY due_date", (item["id"],))
    return jsonify(history=history)


def check_prescription(values):
    medicine = values.get("medicine_id")
    if medicine and not query_one("SELECT id FROM medicines WHERE id = ?", (medicine,)):
        raise v.ApiError("Validation failed.", 400, {"medicine_id": "does not exist"})
    if values.get("status") in ("active", "completed") and not medicine:
        raise v.ApiError("Validation failed.", 400, {"medicine_id": "is required for this status"})
    start, end = values.get("start_date"), values.get("end_date")
    if start and end and end < start:
        raise v.ApiError("Validation failed.", 400, {"end_date": "cannot be before start_date"})


@bp.post("/patients/<int:patient_id>/prescriptions")
@login_required
def create_prescription(patient_id):
    find("patients", patient_id, "Patient")
    values = v.validate(v.request_data(), PRESCRIPTION_RULES, ("medicine_id",))
    values["status"] = values.get("status") or "active"
    check_prescription(values)
    prescription_id = insert("prescriptions", {"patient_id": patient_id, **values})
    log_activity(current_user()["id"], "created", "prescription", prescription_id)
    return jsonify(prescription=find("prescriptions", prescription_id, "Prescription")), 201


@bp.patch("/prescriptions/<int:prescription_id>")
@login_required
def update_prescription(prescription_id):
    old = find("prescriptions", prescription_id, "Prescription")
    values = v.validate(v.request_data(), PRESCRIPTION_RULES, ("status",), partial=True)
    check_prescription({**old, **values})
    update("prescriptions", prescription_id, values)
    log_activity(current_user()["id"], "updated", "prescription", prescription_id)
    return jsonify(prescription=find("prescriptions", prescription_id, "Prescription"))


@bp.post("/patients/<int:patient_id>/prescriptions/upload")
@login_required
def upload_prescription(patient_id):
    find("patients", patient_id, "Patient")
    filename = storage.save_prescription_upload(request.files.get("file"))
    prescription_id = insert("prescriptions", {
        "patient_id": patient_id, "status": "pending_ocr", "upload_filename": filename})
    log_activity(current_user()["id"], "uploaded", "prescription", prescription_id)
    return jsonify(prescription=find("prescriptions", prescription_id, "Prescription")), 201


@bp.get("/prescriptions/<int:prescription_id>/file")
@login_required
def prescription_file(prescription_id):
    row = find("prescriptions", prescription_id, "Prescription")
    if not row["upload_filename"] or not storage.upload_path(row["upload_filename"]).is_file():
        raise v.ApiError("No file for this prescription.", 404)
    return send_file(storage.upload_path(row["upload_filename"]))
