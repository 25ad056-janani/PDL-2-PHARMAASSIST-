"""Serves the frontend pages from a Flask app. No API or database code lives here.

Integration with the PharmaAssist backend (two lines, see README.md):
    from integration import create_blueprint
    app.register_blueprint(create_blueprint(), url_prefix="/app")
"""
from pathlib import Path

from flask import Blueprint, render_template

ROOT = Path(__file__).resolve().parent

# endpoint name -> (URL path, template, page title)
PAGES = {
    "home": ("/", "dashboard", "Dashboard"),
    "login": ("/login", "login", "Sign in"),
    "register": ("/register", "register", "Create account"),
    "forgot_password": ("/forgot-password", "forgot_password", "Forgot password"),
    "patients": ("/patients", "patients", "Patients"),
    "patient": ("/patient", "patient", "Patient details"),
    "medicines": ("/medicines", "medicines", "Medicines"),
    "medicine": ("/medicine", "medicine", "Medicine details"),
    "scanner": ("/scanner", "scanner", "Prescription scanner"),
    "inventory": ("/inventory", "inventory", "Inventory"),
    "adherence": ("/adherence", "adherence", "Medication adherence"),
    "formulary": ("/formulary", "formulary", "Formulary"),
    "refills": ("/refills", "refills", "Refill planner"),
    "reports": ("/reports", "reports", "Reports"),
    "notifications": ("/notifications", "notifications", "Notifications"),
    "settings": ("/settings", "settings", "Settings"),
    "profile": ("/profile", "profile", "My profile"),
}


def create_blueprint(demo=False):
    """demo=True makes the pages use in-browser sample data instead of the backend."""
    bp = Blueprint("frontend", __name__, template_folder=str(ROOT),
                   static_folder=str(ROOT / "static"), static_url_path="/static")

    for endpoint, (path, template, title) in PAGES.items():
        def view(template=template, title=title):
            return render_template(f"templates/{template}.html", page=template,
                                   title=title, demo=demo)
        bp.add_url_rule(path, endpoint, view)
    return bp
