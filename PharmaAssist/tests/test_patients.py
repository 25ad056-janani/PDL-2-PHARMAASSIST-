import io

PATIENT = {"patient_code": "PA-0100", "full_name": "Meena Fictional",
           "date_of_birth": "1990-05-05", "gender": "female"}


def test_patient_crud_and_search(admin):
    created = admin.post("/api/patients", json=PATIENT)
    assert created.status_code == 201
    pid = created.json["patient"]["id"]
    assert admin.post("/api/patients", json=PATIENT).status_code == 409
    assert admin.get(f"/api/patients/{pid}").json["patient"]["full_name"] == PATIENT["full_name"]
    changed = admin.patch(f"/api/patients/{pid}", json={"phone": "0000000000"})
    assert changed.json["patient"]["phone"] == "0000000000"
    assert admin.get("/api/patients?q=meena").json["total"] == 1
    assert admin.get("/api/patients?q=%25").json["total"] == 0
    assert admin.delete(f"/api/patients/{pid}").status_code == 200
    assert admin.get(f"/api/patients/{pid}").status_code == 404


def test_patient_validation(admin):
    bad = admin.post("/api/patients", json={**PATIENT, "date_of_birth": "2999-01-01",
                                            "gender": "x", "formulary_plan_id": "abc"})
    assert bad.status_code == 400
    assert set(bad.json["fields"]) == {"date_of_birth", "gender", "formulary_plan_id"}
    assert admin.post("/api/patients", json=[1]).status_code == 400
    assert admin.patch("/api/patients/1", json={"full_name": ""}).status_code == 400
    assert admin.get("/api/patients/99999999999999999999").status_code == 404


def test_profile_history_and_delete_cascade(admin):
    profile = admin.get("/api/patients/1/profile").json
    assert profile["prescriptions"] and profile["adherence_records"]
    assert admin.get("/api/patients/1/medication-history").json["history"][0]["refills"]
    assert admin.delete("/api/patients/1").status_code == 200


def test_prescription_and_upload(admin, app):
    made = admin.post("/api/patients/1/prescriptions", json={"medicine_id": 2})
    assert made.status_code == 201
    rx = made.json["prescription"]["id"]
    assert admin.patch(f"/api/prescriptions/{rx}",
                       json={"status": "completed"}).status_code == 200

    fake = admin.post("/api/patients/1/prescriptions/upload",
                      data={"file": (io.BytesIO(b"not a png"), "x.png")})
    assert fake.status_code == 400
    ok = admin.post("/api/patients/1/prescriptions/upload",
                    data={"file": (io.BytesIO(b"%PDF-1.4 demo"), "../../scan.pdf")})
    assert ok.status_code == 201
    name = ok.json["prescription"]["upload_filename"]
    assert "scan" not in name
    download = admin.get(f"/api/prescriptions/{ok.json['prescription']['id']}/file")
    assert download.data.startswith(b"%PDF-")
    download.close()
    admin.delete("/api/patients/1")
    from pathlib import Path
    assert not (Path(app.config["UPLOAD_FOLDER"]) / name).exists()
