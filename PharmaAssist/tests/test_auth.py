from database import query_one

NEW = {"full_name": "New User", "email": "new@example.com", "password": "Secret123"}


def test_register_hashes_password_and_forces_staff(app, client):
    response = client.post("/api/auth/register", json={**NEW, "role": "admin"})
    assert response.status_code == 201
    assert response.json["user"]["role"] == "staff"
    assert "password_hash" not in response.json["user"]
    with app.app_context():
        assert query_one("SELECT password_hash FROM users")["password_hash"] != NEW["password"]


def test_register_rejects_duplicates_and_bad_input(client):
    client.post("/api/auth/register", json=NEW)
    assert client.post("/api/auth/register",
                       json={**NEW, "email": "NEW@example.com"}).status_code == 409
    bad = client.post("/api/auth/register", json={"email": "x", "password": "short"})
    assert bad.status_code == 400
    assert set(bad.json["fields"]) == {"full_name", "email", "password"}


def test_login_logout_and_protection(client):
    client.post("/api/auth/register", json=NEW)
    assert client.get("/api/patients").status_code == 401
    assert client.post("/api/auth/login",
                       json={**NEW, "password": "Wrong1234"}).status_code == 401
    assert client.post("/api/auth/login", json=NEW).status_code == 200
    assert client.get("/api/auth/me").json["user"]["email"] == NEW["email"]
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_lockout_after_repeated_failures(client):
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "a@b.co", "password": "nope"})
    assert client.post("/api/auth/login",
                       json={"email": "a@b.co", "password": "nope"}).status_code == 429


def test_csrf_required_when_enabled(app, client):
    app.config["CSRF_ENABLED"] = True
    assert client.post("/api/auth/register", json=NEW).status_code == 400
    token = client.get("/api/auth/csrf").json["csrf_token"]
    assert client.post("/api/auth/register", json=NEW,
                       headers={"X-CSRFToken": token}).status_code == 201
    login = client.post("/api/auth/login", json=NEW, headers={"X-CSRFToken": token})
    assert login.json["csrf_token"] != token
    assert client.post("/api/auth/logout", headers={"X-CSRFToken": token}).status_code == 400
    assert client.post("/api/auth/logout",
                       headers={"X-CSRFToken": login.json["csrf_token"]}).status_code == 200


def test_roles(admin, app):
    from conftest import make_client
    staff = make_client(app, "staff")
    assert staff.get("/api/users").status_code == 403
    assert staff.delete("/api/patients/1").status_code == 403
    staff_id = staff.get("/api/auth/me").json["user"]["id"]
    assert admin.patch(f"/api/users/{staff_id}/role",
                       json={"role": "pharmacist"}).status_code == 200
    assert staff.delete("/api/patients/1").status_code == 200
