"""Dashboard figures calculated from SQLite."""
from datetime import date, timedelta

from flask import Blueprint, current_app, jsonify

from database import query_all, query_one
from routes.auth import login_required

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


def count(sql, params=()):
    return query_one(sql, params)["n"]


@bp.get("/summary")
@login_required
def summary():
    cfg = current_app.config
    since, today = day(-cfg["ADHERENCE_DAYS"]), day(0)
    attention = count(
        "SELECT COUNT(*) AS n FROM ("
        " SELECT patient_id FROM adherence_records WHERE record_date >= ?"
        "  GROUP BY patient_id HAVING 100.0 * SUM(taken_doses) / SUM(scheduled_doses) < ?"
        " UNION SELECT patient_id FROM pharmacist_reviews WHERE status = 'pending'"
        " UNION SELECT pr.patient_id FROM refill_records r"
        "  JOIN prescriptions pr ON pr.id = r.prescription_id"
        "  WHERE r.refilled_date IS NULL AND r.due_date < ? AND pr.status = 'active')",
        (since, cfg["ADHERENCE_THRESHOLD"], today))
    return jsonify(
        total_patients=count("SELECT COUNT(*) AS n FROM patients"),
        total_medicines=count("SELECT COUNT(*) AS n FROM medicines"),
        active_prescriptions=count("SELECT COUNT(*) AS n FROM prescriptions WHERE status = 'active'"),
        patients_requiring_attention=attention,
        pending_reviews=count("SELECT COUNT(*) AS n FROM pharmacist_reviews WHERE status = 'pending'"),
        upcoming_refills=count(
            "SELECT COUNT(*) AS n FROM refill_records r JOIN prescriptions pr"
            " ON pr.id = r.prescription_id WHERE r.refilled_date IS NULL AND pr.status = 'active'"
            " AND r.due_date BETWEEN ? AND ?", (today, day(cfg["REFILL_WINDOW_DAYS"]))),
        expiring_medicines=count(
            "SELECT COUNT(DISTINCT medicine_id) AS n FROM inventory WHERE quantity > 0"
            " AND expiry_date BETWEEN ? AND ?", (today, day(cfg["EXPIRY_WINDOW_DAYS"]))),
        expired_batches=count(
            "SELECT COUNT(*) AS n FROM inventory WHERE quantity > 0 AND expiry_date < ?", (today,)))


@bp.get("/adherence")
@login_required
def adherence():
    """Overall percentage and a daily series for charts. percent is null without data."""
    since = day(-current_app.config["ADHERENCE_DAYS"])
    daily = query_all(
        "SELECT record_date AS date, ROUND(100.0 * SUM(taken_doses) / SUM(scheduled_doses), 1)"
        " AS percent FROM adherence_records WHERE record_date >= ?"
        " GROUP BY record_date ORDER BY record_date", (since,))
    overall = query_one(
        "SELECT ROUND(100.0 * SUM(taken_doses) / SUM(scheduled_doses), 1) AS percent"
        " FROM adherence_records WHERE record_date >= ?", (since,))
    return jsonify(overall_percent=overall["percent"],
                   labels=[r["date"] for r in daily], values=[r["percent"] for r in daily])


@bp.get("/activities")
@login_required
def activities():
    return jsonify(activities=query_all(
        "SELECT a.id, a.action, a.entity_type, a.entity_id, a.created_at, u.full_name AS user_name"
        " FROM activity_logs a LEFT JOIN users u ON u.id = a.user_id ORDER BY a.id DESC LIMIT 20"))
