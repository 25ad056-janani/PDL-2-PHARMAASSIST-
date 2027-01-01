"""Run the existing backend with this frontend attached, without editing the backend.

    python run_with_backend.py      then open http://127.0.0.1:5001/app/
"""
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "PharmaAssist"
sys.path.insert(0, str(BACKEND))

from app import create_app  # noqa: E402  (the backend's factory)

from integration import create_blueprint  # noqa: E402


def build(overrides=None):
    app = create_app(overrides)
    app.register_blueprint(create_blueprint(), url_prefix="/app")
    return app


if __name__ == "__main__":
    build().run(host="127.0.0.1", port=5001)
