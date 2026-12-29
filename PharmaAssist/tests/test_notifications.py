def test_notification_lifecycle_and_ownership(admin, app):
    from conftest import make_client
    staff = make_client(app, "staff")
    made = admin.post("/api/notifications", json={"title": "Refill", "message": "Due soon",
                                                  "category": "refill"})
    assert made.status_code == 201
    nid = made.json["notification"]["id"]
    assert admin.get("/api/notifications").json["unread_count"] == 1
    assert staff.patch(f"/api/notifications/{nid}/read").status_code == 404
    assert staff.post("/api/notifications",
                      json={"title": "a", "message": "b", "user_id": 1}).status_code == 403
    assert admin.patch(f"/api/notifications/{nid}/read").json["notification"]["read_at"]
    assert admin.get("/api/notifications?unread=1").json["notifications"] == []
    assert admin.delete(f"/api/notifications/{nid}").status_code == 200
    assert admin.get("/api/notifications").json["notifications"] == []
    assert len(admin.get("/api/notifications/history").json["notifications"]) == 1
