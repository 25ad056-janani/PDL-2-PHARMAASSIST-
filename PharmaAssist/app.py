"""PharmaAssist application factory and entry point."""
import os
import secrets
import sqlite3

import click
from flask import Flask, jsonify, request, session
from werkzeug.exceptions import HTTPException

from config import Config, load_secret_key
from database import close_db, init_db
from routes import auth, dashboard, medicines, notifications, patients, reports
from services.validation import ApiError


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = load_secret_key(app.config["INSTANCE_DIR"])
    app.json.sort_keys = False

    init_db(app)
    app.teardown_appcontext(close_db)
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.extensions["report_providers"] = {}   # teammates may override report data here
    app.extensions["login_failures"] = {}

    @app.before_request
    def protect_from_csrf():
        if not app.config["CSRF_ENABLED"] or request.method in ("GET", "HEAD", "OPTIONS"):
            return
        sent = request.headers.get("X-CSRFToken") or request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
            raise ApiError("CSRF token missing or invalid.", 400)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(ApiError)
    def api_error(error):
        body = {"error": error.message}
        if error.fields:
            body["fields"] = error.fields
        return jsonify(body), error.status

    @app.errorhandler(sqlite3.IntegrityError)
    def integrity_error(error):
        app.logger.info("Integrity error: %s", error)
        return jsonify(error="The record conflicts with existing data (duplicate or still in use)."), 409

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.errorhandler(Exception)
    def unexpected_error(error):
        app.logger.exception("Unhandled error")
        return jsonify(error="An unexpected server error occurred."), 500

    for module in (auth, patients, medicines, dashboard, notifications, reports):
        app.register_blueprint(module.bp)

    @app.get("/")
    def index():
        return jsonify(application="PharmaAssist API", status="running",
                       documentation="BACKEND_API_DOCUMENTATION.md")

    @app.cli.command("create-user")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option("--role", type=click.Choice(auth.ROLES), default="admin", show_default=True)
    def create_user_command(name, email, password, role):
        """Create a user with any role (use this for the first admin)."""
        try:
            auth.create_user(name, email, password, role)
        except ApiError as error:
            raise click.ClickException(f"{error.message} {error.fields or ''}")
        click.echo(f"Created {role} account for {email}.")

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5001, debug=os.environ.get("FLASK_DEBUG") == "1")
