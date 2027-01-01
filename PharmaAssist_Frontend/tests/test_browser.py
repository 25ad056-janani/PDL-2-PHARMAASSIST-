"""Interaction tests in a real browser (needs: playwright install chromium)."""
import base64
import uuid

import pytest
from playwright.sync_api import expect

APP_PAGES = ["/", "/patients", "/patient?id=1", "/medicines", "/medicine?id=1", "/scanner", "/inventory",
             "/adherence", "/formulary", "/refills", "/reports", "/notifications", "/settings", "/profile"]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def sign_in(page, url, email, password):
    page.goto(url + "/login")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("#loginForm [type=submit]")
    expect(page.locator("#stats .stat")).to_have_count(8)


def modal(page):
    return page.locator(".modal.show")


@pytest.fixture(params=["demo", "live"])
def app(request, page):
    if request.param == "demo":
        url = request.getfixturevalue("demo_url")
        sign_in(page, url, "demo@pharmaassist.test", "Demo1234")
    else:
        url = request.getfixturevalue("live_url")
        sign_in(page, url, "admin@example.com", "Testpass123")
    return page, url


def test_all_pages_load_without_errors_on_desktop_and_mobile(app):
    page, url = app
    for width in (1366, 375):
        page.set_viewport_size({"width": width, "height": 800})
        for path in APP_PAGES:
            page.goto(url + path)
            page.wait_for_load_state("networkidle")
            expect(page.locator("#main .spinner-border")).to_have_count(0)
            expect(page.locator("#pageAlert .alert")).to_have_count(0)
            overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            assert overflow <= 1, f"{path} scrolls sideways at {width}px by {overflow}px"


def test_patient_add_search_edit_delete(app):
    page, url = app
    code = "T-" + uuid.uuid4().hex[:6]
    page.goto(url + "/patients")
    page.click("#add")
    modal(page).locator("[type=submit]").click()
    expect(modal(page).locator(".is-invalid").first).to_be_visible()
    modal(page).locator("[name=patient_code]").fill(code)
    modal(page).locator("[name=full_name]").fill("<img src=x onerror=alert(1)> " + code)
    modal(page).locator("[name=date_of_birth]").fill("1990-05-05")
    modal(page).locator("[name=gender]").select_option("other")
    modal(page).locator("[type=submit]").click()
    expect(modal(page)).to_have_count(0)
    page.fill("#table input[type=search]", code)
    row = page.locator("#table tbody tr")
    expect(row).to_have_count(1)
    expect(row.locator("img")).to_have_count(0)  # typed markup stays text
    row.locator("[data-edit]").click()
    modal(page).locator("[name=full_name]").fill("Edited " + code)
    modal(page).locator("[type=submit]").click()
    expect(row).to_contain_text("Edited " + code)
    row.locator("[data-delete]").click()
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#table tbody")).to_contain_text("No records")


def test_medicine_add_duplicate_edit_and_details(app):
    page, url = app
    name = "Med" + uuid.uuid4().hex[:6]
    page.goto(url + "/medicines")
    for attempt in (1, 2):
        page.click("#add")
        for field, value in {"name": name, "generic_name": "Testine", "strength": "5 mg", "form": "tablet"}.items():
            modal(page).locator(f"[name={field}]").fill(value)
        modal(page).locator("[type=submit]").click()
        if attempt == 1:
            expect(modal(page)).to_have_count(0)
    expect(modal(page).locator(".form-error")).to_contain_text("exists")
    modal(page).locator(".btn-close").click()
    page.fill("#table input[type=search]", name)
    page.locator("#table tbody a.fw-semibold").click()
    page.click("#edit")
    modal(page).locator("[name=unit_price]").fill("12.5")
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#summary")).to_contain_text("12.50")


def test_upload_and_verify_prescription(app):
    page, url = app
    page.goto(url + "/scanner")
    page.click("#uploadForm [type=submit]")
    expect(page.locator("#uploadForm .is-invalid").first).to_be_attached()
    page.select_option("#patient", index=1)
    page.set_input_files("#file", files=[{"name": "rx.png", "mimeType": "image/png", "buffer": PNG}])
    expect(page.locator("#preview img")).to_be_visible()
    page.click("#uploadForm [type=submit]")
    expect(page.locator("#verifyForm")).to_be_visible()
    page.select_option("#medicine", index=1)
    page.fill("#dosage", "1 tablet")
    page.fill("#frequency", "once daily")
    page.check("#checked")
    page.click("#verifyForm [type=submit]")
    expect(page.locator(".toast").last).to_contain_text("verified")


def test_stock_dose_compare_notification_and_logout(app):
    page, url = app
    page.goto(url + "/inventory")
    page.click("#stockOut")
    modal(page).locator("[name=batch]").select_option(index=1)
    modal(page).locator("[name=units]").fill("999999")
    modal(page).locator("[name=reason]").fill("test")
    modal(page).locator("[type=submit]").click()
    expect(modal(page).locator(".invalid-feedback")).to_contain_text("Only")
    modal(page).locator("[name=units]").fill("1")
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#moves")).to_contain_text("Stock out")

    page.goto(url + "/adherence")
    page.click("#logDose")
    modal(page).locator("[name=patient]").select_option(index=1)
    modal(page).locator("[name=medicine]").fill("LogMed")
    modal(page).locator("[name=time]").fill("08:00")
    modal(page).locator("[name=status]").select_option("delayed")
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#doses")).to_contain_text("LogMed")

    page.goto(url + "/formulary")
    page.select_option("#a", index=1)
    page.select_option("#b", index=2)
    page.click("#compareForm [type=submit]")
    expect(page.locator("#comparison")).to_contain_text("Monthly list cost")

    page.goto(url + "/refills")
    page.fill("#quantity", "30")
    page.fill("#perDay", "2")
    page.click("#planForm [type=submit]")
    expect(page.locator("#planResult")).to_contain_text("15 full days")

    page.goto(url + "/notifications")
    page.click("#add")
    modal(page).locator("[name=title]").fill("Call patient")
    modal(page).locator("[name=category]").select_option("general")
    modal(page).locator("[name=message]").fill("Follow up today")
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#list")).to_contain_text("Call patient")
    page.click("#readAll")
    expect(page.locator("#list [data-read]")).to_have_count(0)

    page.click("#userMenu")
    page.click("#logoutButton")
    modal(page).locator("[type=submit]").click()
    expect(page.locator("#pageAlert")).to_contain_text("signed out")
    page.goto(url + "/patients")
    expect(page).to_have_url(url + "/login?expired=1")


@pytest.mark.parametrize("fixture", ["demo_url", "live_url"])
def test_register_validation_password_toggle_and_forgot(request, page, fixture):
    url = request.getfixturevalue(fixture)
    email = f"u{uuid.uuid4().hex[:6]}@example.com"
    page.goto(url + "/register")
    page.fill("#full_name", "New Person")
    page.fill("#email", email)
    page.fill("#password", "Password1")
    page.fill("#confirm", "Password2")
    page.click("[data-toggle=password]")
    expect(page.locator("#password")).to_have_attribute("type", "text")
    page.click("#registerForm [type=submit]")
    expect(page.locator(".invalid-feedback")).to_contain_text("do not match")
    page.fill("#confirm", "Password1")
    page.click("#registerForm [type=submit]")
    expect(page.locator("#pageAlert")).to_contain_text("Account created")
    page.fill("#email", email)
    page.fill("#password", "wrongpass1")
    page.click("#loginForm [type=submit]")
    expect(page.locator(".form-error")).to_contain_text("Invalid email or password")
    page.goto(url + "/forgot-password")
    page.fill("#email", email)
    page.click("#forgotForm [type=submit]")
    expect(page.locator("#requestText")).to_have_value(f"Please reset the PharmaAssist password for {email}.")


def test_reports_download_from_backend(page, live_url):
    sign_in(page, live_url, "admin@example.com", "Testpass123")
    page.goto(live_url + "/reports")
    expect(page.locator("#table tbody tr").first).to_be_visible()
    for button, ending in (("#csv", ".csv"), ("#pdf", ".pdf")):
        with page.expect_download() as download:
            page.click(button)
        assert download.value.suggested_filename.endswith(ending)
