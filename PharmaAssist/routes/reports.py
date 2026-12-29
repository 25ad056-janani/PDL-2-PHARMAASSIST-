"""CSV and PDF export."""
import io
from datetime import date

from flask import Blueprint, jsonify, request, send_file

from database import log_activity, query_one
from routes.auth import current_user, login_required
from services import report_service
from services import validation as v

bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@bp.get("/<kind>")
@login_required
def report(kind):
    if kind not in report_service.REPORTS:
        raise v.ApiError("Unknown report type.", 404)
    fmt = request.args.get("format", "json")
    if fmt not in ("json", "csv", "pdf"):
        raise v.ApiError("format must be json, csv or pdf.")

    patient_id = None
    if "patient_id" in request.args:
        if kind not in ("patients", "adherence"):
            raise v.ApiError("patient_id is not supported for this report.")
        patient_id = v.validate(request.args.to_dict(), {"patient_id": v.positive_int},
                                required=("patient_id",))["patient_id"]
        if not query_one("SELECT id FROM patients WHERE id = ?", (patient_id,)):
            raise v.ApiError("Patient not found.", 404)

    title, columns = report_service.REPORTS[kind]
    rows = report_service.rows_for(kind, patient_id)
    if fmt == "json":
        return jsonify(title=title, columns=columns,
                       rows=[{c: row.get(c) for c in columns} for row in rows])

    content = (report_service.to_csv(columns, rows) if fmt == "csv"
               else report_service.to_pdf(title, columns, rows))
    log_activity(current_user()["id"], f"exported {fmt}", f"{kind} report")
    return send_file(io.BytesIO(content), as_attachment=True,
                     download_name=f"{kind}_report_{date.today():%Y%m%d}.{fmt}",
                     mimetype="text/csv" if fmt == "csv" else "application/pdf")
