"""Per-user notifications. Deleting hides a notification but keeps it in history."""
from flask import Blueprint, jsonify, request

from database import execute, insert, log_activity, query_all, query_one
from routes.auth import current_user, login_required
from services import validation as v

bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")

RULES = {"title": v.text(100), "message": v.text(1000), "patient_id": v.positive_int,
         "user_id": v.positive_int,
         "category": v.choice("general", "refill", "adherence", "expiry", "review")}


def own(notification_id):
    row = query_one("SELECT * FROM notifications WHERE id = ? AND user_id = ? AND deleted_at IS NULL",
                    (v.check_id(notification_id), current_user()["id"]))
    if not row:
        raise v.ApiError("Notification not found.", 404)
    return row


def listing(extra=""):
    limit, offset = v.page_args()
    return query_all(f"SELECT * FROM notifications WHERE user_id = ? {extra}"
                     " ORDER BY id DESC LIMIT ? OFFSET ?", (current_user()["id"], limit, offset))


@bp.get("")
@login_required
def list_notifications():
    unread = " AND read_at IS NULL" if request.args.get("unread") == "1" else ""
    total_unread = query_one("SELECT COUNT(*) AS n FROM notifications WHERE user_id = ?"
                             " AND read_at IS NULL AND deleted_at IS NULL",
                             (current_user()["id"],))["n"]
    return jsonify(notifications=listing("AND deleted_at IS NULL" + unread),
                   unread_count=total_unread)


@bp.get("/history")
@login_required
def history():
    return jsonify(notifications=listing())


@bp.post("")
@login_required
def create_notification():
    values = v.validate(v.request_data(), RULES, ("title", "message"))
    values["category"] = values.get("category") or "general"
    me = current_user()
    values["user_id"] = values.get("user_id") or me["id"]
    if values["user_id"] != me["id"] and me["role"] == "staff":
        raise v.ApiError("Only pharmacists and admins can notify other users.", 403)
    for column, table in (("user_id", "users"), ("patient_id", "patients")):
        if values.get(column) and not query_one(f"SELECT id FROM {table} WHERE id = ?",
                                                (values[column],)):
            raise v.ApiError("Validation failed.", 400, {column: "does not exist"})
    notification_id = insert("notifications", values)
    log_activity(me["id"], "created", "notification", notification_id)
    return jsonify(notification=query_one("SELECT * FROM notifications WHERE id = ?",
                                          (notification_id,))), 201


@bp.patch("/<int:notification_id>/read")
@login_required
def mark_read(notification_id):
    own(notification_id)
    execute("UPDATE notifications SET read_at = COALESCE(read_at, datetime('now')) WHERE id = ?",
            (notification_id,))
    return jsonify(notification=own(notification_id))


@bp.delete("/<int:notification_id>")
@login_required
def delete_notification(notification_id):
    own(notification_id)
    execute("UPDATE notifications SET deleted_at = datetime('now') WHERE id = ?", (notification_id,))
    return jsonify(message="Notification deleted.")
