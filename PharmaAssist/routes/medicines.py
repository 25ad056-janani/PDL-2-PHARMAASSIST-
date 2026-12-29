"""Medicine CRUD and search. Stock operations belong to the inventory module."""
from flask import Blueprint, jsonify, request

from database import execute, insert, log_activity, query_all, query_one, update
from routes.auth import current_user, login_required, role_required
from services import validation as v

bp = Blueprint("medicines", __name__, url_prefix="/api/medicines")

RULES = {"name": v.text(100), "generic_name": v.text(100), "strength": v.text(50),
         "form": v.text(50), "manufacturer": v.text(100), "unit_price": v.price}
REQUIRED = ("name", "generic_name", "strength", "form")


def find(medicine_id):
    row = query_one("SELECT * FROM medicines WHERE id = ?", (v.check_id(medicine_id),))
    if not row:
        raise v.ApiError("Medicine not found.", 404)
    return row


def check_duplicate(values, medicine_id=None):
    if query_one("SELECT id FROM medicines WHERE name = ? AND strength = ? AND form = ?"
                 " AND id IS NOT ?",
                 (values["name"], values["strength"], values["form"], medicine_id)):
        raise v.ApiError("This medicine, strength and form already exists.", 409)


@bp.get("")
@login_required
def search_medicines():
    term = v.like_pattern(request.args.get("q", "").strip()[:100])
    limit, offset = v.page_args()
    where = "WHERE name LIKE ? ESCAPE '\\' OR generic_name LIKE ? ESCAPE '\\'"
    total = query_one(f"SELECT COUNT(*) AS n FROM medicines {where}", (term, term))["n"]
    rows = query_all(f"SELECT * FROM medicines {where} ORDER BY name, id LIMIT ? OFFSET ?",
                     (term, term, limit, offset))
    return jsonify(medicines=rows, total=total, limit=limit, offset=offset)


@bp.post("")
@login_required
def create_medicine():
    values = v.validate(v.request_data(), RULES, REQUIRED)
    if values.get("unit_price") is None:
        values["unit_price"] = 0
    check_duplicate(values)
    medicine_id = insert("medicines", values)
    log_activity(current_user()["id"], "created", "medicine", medicine_id)
    return jsonify(medicine=find(medicine_id)), 201


@bp.get("/<int:medicine_id>")
@login_required
def get_medicine(medicine_id):
    return jsonify(medicine=find(medicine_id))


@bp.route("/<int:medicine_id>", methods=["PUT", "PATCH"])
@login_required
def update_medicine(medicine_id):
    old = find(medicine_id)
    values = v.validate(v.request_data(), RULES, REQUIRED, partial=True)
    if "unit_price" in values and values["unit_price"] is None:
        values["unit_price"] = 0
    check_duplicate({**old, **values}, medicine_id)
    update("medicines", medicine_id, values, touch=True)
    log_activity(current_user()["id"], "updated", "medicine", medicine_id)
    return jsonify(medicine=find(medicine_id))


@bp.delete("/<int:medicine_id>")
@role_required("admin", "pharmacist")
def delete_medicine(medicine_id):
    find(medicine_id)
    # Foreign keys refuse this (409) while prescriptions, stock or formulary rows use it.
    execute("DELETE FROM medicines WHERE id = ?", (medicine_id,))
    log_activity(current_user()["id"], "deleted", "medicine", medicine_id)
    return jsonify(message="Medicine deleted.")
