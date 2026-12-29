def test_summary_uses_real_data(admin):
    data = admin.get("/api/dashboard/summary").json
    assert data == {
        "total_patients": 2, "total_medicines": 2, "active_prescriptions": 2,
        "patients_requiring_attention": 1, "pending_reviews": 1, "upcoming_refills": 1,
        "expiring_medicines": 1, "expired_batches": 0}


def test_adherence_and_activities(admin):
    data = admin.get("/api/dashboard/adherence").json
    assert data["overall_percent"] == 83.3
    assert len(data["labels"]) == len(data["values"]) == 2
    assert admin.get("/api/dashboard/activities").json["activities"]


def test_dashboard_requires_login(client):
    for name in ("summary", "adherence", "activities"):
        assert client.get(f"/api/dashboard/{name}").status_code == 401
