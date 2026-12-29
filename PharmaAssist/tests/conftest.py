import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app  # noqa: E402
from routes import auth  # noqa: E402

PASSWORD = "Testpass123"


@pytest.fixture
def app(tmp_path):
    return create_app({
        "TESTING": True, "SECRET_KEY": "test-only", "CSRF_ENABLED": False,
        "DATABASE": str(tmp_path / "test.db"), "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SEED_SAMPLE_DATA": True})


def make_client(app, role):
    with app.app_context():
        auth.create_user(f"Test {role}", f"{role}@example.com", PASSWORD, role)
    client = app.test_client()
    response = client.post("/api/auth/login",
                           json={"email": f"{role}@example.com", "password": PASSWORD})
    assert response.status_code == 200
    return client


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(app):
    return make_client(app, "admin")


@pytest.fixture
def staff(app):
    return make_client(app, "staff")
