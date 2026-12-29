"""Registration, login, logout, sessions and roles."""
import time
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import insert, log_activity, query_all, query_one, update
from services import validation as v

bp = Blueprint("auth", __name__, url_prefix="/api")

ROLES = ("admin", "pharmacist", "staff")
PUBLIC_COLUMNS = "id, full_name, email, role, created_at"
DUMMY_HASH = generate_password_hash("not-a-real-password")


def current_user():
    if "user" not in g:
        user_id = session.get("user_id")
        g.user = query_one(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE id = ?",
                           (user_id,)) if user_id else None
    return g.user


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            raise v.ApiError("Login required.", 401)
        return view(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user()["role"] not in roles:
                raise v.ApiError("You do not have permission for this action.", 403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def password(value):
    if not isinstance(value, str) or not 8 <= len(value) <= 128:
        raise ValueError("must be 8 to 128 characters")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("must contain a letter and a number")
    return value


def create_user(full_name, email, raw_password, role="staff"):
    clean = v.validate(
        {"full_name": full_name, "email": email, "password": raw_password},
        {"full_name": v.text(100), "email": v.email, "password": password},
        required=("full_name", "email", "password"))
    if query_one("SELECT id FROM users WHERE email = ?", (clean["email"],)):
        raise v.ApiError("An account with this email already exists.", 409)
    user_id = insert("users", {"full_name": clean["full_name"], "email": clean["email"],
                               "password_hash": generate_password_hash(clean["password"]),
                               "role": role})
    log_activity(user_id, "registered", "user", user_id)
    return query_one(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE id = ?", (user_id,))


def new_token():
    return current_app.jinja_env.globals["csrf_token"]()


@bp.get("/auth/csrf")
def csrf():
    return jsonify(csrf_token=new_token())


@bp.post("/auth/register")
def register():
    data = v.request_data()
    # Role is never read from the request: everyone who self-registers is staff.
    user = create_user(data.get("full_name"), data.get("email"), data.get("password"))
    return jsonify(user=user), 201


@bp.post("/auth/login")
def login():
    data = v.request_data()
    email = str(data.get("email", "")).strip().lower()[:254]
    raw = str(data.get("password", ""))[:128]

    failures = current_app.extensions["login_failures"]
    count, since = failures.get(email, (0, 0.0))
    if time.monotonic() - since > current_app.config["LOGIN_LOCK_SECONDS"]:
        count = 0
    if count >= current_app.config["LOGIN_MAX_FAILURES"]:
        raise v.ApiError("Too many failed attempts. Try again in a few minutes.", 429)

    row = query_one("SELECT id, password_hash FROM users WHERE email = ?", (email,))
    valid = check_password_hash(row["password_hash"] if row else DUMMY_HASH, raw)
    if not row or not valid:
        failures[email] = (count + 1, time.monotonic())
        raise v.ApiError("Invalid email or password.", 401)

    failures.pop(email, None)
    session.clear()
    session.permanent = True
    session["user_id"] = row["id"]
    g.pop("user", None)
    log_activity(row["id"], "logged in", "user", row["id"])
    return jsonify(user=current_user(), csrf_token=new_token())


@bp.post("/auth/logout")
@login_required
def logout():
    log_activity(current_user()["id"], "logged out", "user", current_user()["id"])
    session.clear()
    return jsonify(message="Logged out.")


@bp.get("/auth/me")
@login_required
def me():
    return jsonify(user=current_user())


@bp.get("/users")
@role_required("admin")
def list_users():
    return jsonify(users=query_all(f"SELECT {PUBLIC_COLUMNS} FROM users ORDER BY id"))


@bp.patch("/users/<int:user_id>/role")
@role_required("admin")
def change_role(user_id):
    v.check_id(user_id)
    clean = v.validate(v.request_data(), {"role": v.choice(*ROLES)}, required=("role",))
    if user_id == current_user()["id"]:
        raise v.ApiError("You cannot change your own role.", 400)
    if not query_one("SELECT id FROM users WHERE id = ?", (user_id,)):
        raise v.ApiError("User not found.", 404)
    update("users", user_id, clean)
    log_activity(current_user()["id"], f"changed role to {clean['role']}", "user", user_id)
    return jsonify(user=query_one(f"SELECT {PUBLIC_COLUMNS} FROM users WHERE id = ?", (user_id,)))
