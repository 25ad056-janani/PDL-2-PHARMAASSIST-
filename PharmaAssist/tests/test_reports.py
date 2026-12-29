import pytest


@pytest.mark.parametrize("kind", ["patients", "medicines", "adherence", "inventory"])
def test_csv_and_pdf(admin, kind):
    csv_file = admin.get(f"/api/reports/{kind}?format=csv")
    assert csv_file.status_code == 200
    assert "attachment" in csv_file.headers["Content-Disposition"]
    assert len(csv_file.data.decode("utf-8-sig").strip().splitlines()) >= 3
    pdf = admin.get(f"/api/reports/{kind}?format=pdf")
    assert pdf.data.startswith(b"%PDF-")


def test_formula_injection_and_markup_are_neutralised(admin):
    admin.patch("/api/patients/1", json={"allergies": "=1+1 <b>"})
    assert "'=1+1" in admin.get("/api/reports/patients?format=csv").data.decode("utf-8-sig")
    assert admin.get("/api/reports/patients?format=pdf").status_code == 200


def test_invalid_requests(admin):
    assert admin.get("/api/reports/secrets").status_code == 404
    assert admin.get("/api/reports/patients?format=exe").status_code == 400
    assert admin.get("/api/reports/patients?patient_id=abc").status_code == 400
    assert admin.get("/api/reports/patients?patient_id=999").status_code == 404
    assert admin.get("/api/reports/medicines?patient_id=1").status_code == 400


def test_teammate_provider(admin, app):
    app.extensions["report_providers"]["inventory"] = lambda: [{"medicine_name": "From module"}]
    assert admin.get("/api/reports/inventory").json["rows"][0]["medicine_name"] == "From module"
