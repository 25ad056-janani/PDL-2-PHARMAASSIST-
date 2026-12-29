MEDICINE = {"name": "Testcillin", "generic_name": "Amoxicillin", "strength": "250 mg",
            "form": "capsule", "unit_price": "4.50"}


def test_medicine_crud_and_search(admin):
    created = admin.post("/api/medicines", json=MEDICINE)
    assert created.status_code == 201
    mid = created.json["medicine"]["id"]
    assert admin.post("/api/medicines",
                      json={**MEDICINE, "name": "TESTCILLIN"}).status_code == 409
    assert admin.get(f"/api/medicines/{mid}").json["medicine"]["unit_price"] == 4.5
    assert admin.put(f"/api/medicines/{mid}",
                     json={"unit_price": 5}).json["medicine"]["unit_price"] == 5
    assert admin.get("/api/medicines?q=amoxi").json["total"] == 1
    assert admin.delete(f"/api/medicines/{mid}").status_code == 200
    assert admin.get(f"/api/medicines/{mid}").status_code == 404


def test_medicine_validation_and_in_use(admin):
    for bad_price in (-1, "nan", "abc", True):
        assert admin.post("/api/medicines",
                          json={**MEDICINE, "unit_price": bad_price}).status_code == 400
    assert admin.post("/api/medicines", json={}).status_code == 400
    assert admin.delete("/api/medicines/1").status_code == 409
