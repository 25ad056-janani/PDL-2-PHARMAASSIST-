# PharmaAssist Frontend

Web interface for PharmaAssist, the Pharmacy Formulary Optimisation and Adherence Assistant (PDL 2).
HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js and Jinja2 templates. **Use fictional data only.**

## Run it on its own (sample data)

Windows:

```bat
cd PharmaAssist_Frontend
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python preview.py
```

Open http://127.0.0.1:5002 and sign in with `demo@pharmaassist.test` / `Demo1234`
(`staff@pharmaassist.test` / `Demo1234` shows the staff role).
Sample data lives in the browser tab. Close the tab to reset it.

Bootstrap, Bootstrap Icons and Chart.js are stored in `static/vendor`, so no internet or Node.js is needed.

## Run it with the backend (real data)

The backend folder `PharmaAssist` must sit next to this folder.

**Option A: no backend edits.** From `PharmaAssist_Frontend`, with the backend's requirements installed:

```bat
python -m pip install -r ..\PharmaAssist\requirements.txt
flask --app ..\PharmaAssist\app create-user
python run_with_backend.py
```

Open http://127.0.0.1:5001/app/.

**Option B: build it into the backend** (the backend owner makes this change).
Add to `PharmaAssist/app.py`, inside `create_app`, just before `return app`:

```python
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent / "PharmaAssist_Frontend"))
from integration import create_blueprint
app.register_blueprint(create_blueprint(), url_prefix="/app")
```

The pages use the same origin as the API, so the session cookie and CSRF token work without CORS.

## Tests

```bat
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest tests
```

The tests cover every page at desktop and phone width, links, forms and the main actions,
on sample data and against the real backend with a temporary database.

## Where each feature gets its data

| Feature | With the backend |
|---|---|
| Sign in, register, sign out, roles | Real |
| Dashboard, patients, medicines, prescriptions, notifications, reports | Real |
| Prescription upload and verification | Real; details are typed by a person |
| Stock overview, expiry and low-stock alerts | Real (read from the inventory report) |
| Adherence history and percentages, refill list | Real (read per patient) |
| Stock in / stock out | **This browser tab only** |
| Single-dose log with "delayed" status | **Sample data, this tab only** |
| Formulary plans, tiers, copays, coverage | **Sample data** (unit prices are real) |
| OCR text extraction | **Example text in demo mode only** |
| Forgot password | Prepares a message for the administrator |
| Profile, password change | Read only / not offered |

The bold rows have no endpoint in `BACKEND_API_DOCUMENTATION.md`, and none were invented.

## Endpoints the team still needs to add

- Read inventory with medicine ids; record stock in and stock out.
- Read formulary plans and entries.
- Record single doses with taken, delayed or missed status.
- Run OCR on an uploaded prescription and return the extracted fields.
- Password reset and change, and profile update.
- List refills and pending prescriptions across patients (today the pages ask once per patient,
  which gets slow with many patients).

When one exists, add it to `static/js/api.js` and use it in the matching page script.

## Files

| Path | Purpose |
|---|---|
| `preview.py` | Standalone development server, sample data |
| `run_with_backend.py` | Starts the existing backend with these pages attached |
| `integration.py` | Flask blueprint: page addresses and static files |
| `components/base.html` | Page skeleton and script loading |
| `components/layout.html` | Signed-in layout |
| `components/auth_layout.html` | Sign-in style layout |
| `components/sidebar.html`, `topbar.html` | Navigation |
| `templates/dashboard.html` | Totals, charts, activity, alerts |
| `templates/login.html`, `register.html`, `forgot_password.html` | Account pages |
| `templates/patients.html`, `patient.html` | Patient list and details |
| `templates/medicines.html`, `medicine.html` | Medicine list and details |
| `templates/scanner.html` | Upload, preview and verification |
| `templates/inventory.html`, `adherence.html`, `formulary.html`, `refills.html` | Pharmacy pages |
| `templates/reports.html`, `notifications.html`, `settings.html`, `profile.html` | Account and reporting pages |
| `static/css/app.css` | Colours, layout, responsive and print styles |
| `static/js/api.js` | The only place that calls documented endpoints |
| `static/js/core.js` | Safe HTML, tables, modals, validation, charts, toasts |
| `static/js/forms.js` | Patient, medicine and prescription forms |
| `static/js/pages/*.js` | One script per page; `auth.js` serves the three account pages |
| `static/js/data/sample-data.js` | All temporary sample data |
| `static/js/data/demo-backend.js` | Answers requests in demo mode only |
| `static/images/logo.svg` | Logo |
| `static/vendor/` | Third-party libraries and their licences |
| `tests/` | `test_pages.py` (pages, links, endpoints), `test_browser.py` (interactions), `conftest.py` |
| `requirements.txt` | Python packages |
