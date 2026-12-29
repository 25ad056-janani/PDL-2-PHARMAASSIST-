# PharmaAssist Backend API and Integration Contract

Base URL: `http://127.0.0.1:5001`. This contract is a proposal until Deekshi, Gomathee and Harshi agree to it.

## Conventions

- Send JSON or ordinary form data. Responses are JSON unless a file is downloaded.
- Login uses a session cookie. Pages served by this Flask app send it automatically.
- Every POST, PUT, PATCH and DELETE needs a CSRF token, as header `X-CSRFToken` or form field `csrf_token`.
- Dates are `YYYY-MM-DD`. Timestamps (`created_at` and similar) are UTC.
- Lists accept `limit` (default 50, maximum 200) and `offset`.

### Errors

```json
{"error": "Validation failed.", "fields": {"date_of_birth": "is required"}}
```

`fields` appears only for field errors. Codes: 400 bad input or CSRF, 401 not logged in,
403 role not allowed, 404 not found, 405 wrong method, 409 duplicate or record in use,
413 file over 5 MB, 429 too many failed logins, 500 server error.

## For Deekshi (frontend)

```js
let {csrf_token} = await (await fetch('/api/auth/csrf')).json();

const res = await fetch('/api/auth/login', {
  method: 'POST',
  headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf_token},
  body: JSON.stringify({email, password})
});
const data = await res.json();
if (res.ok) csrf_token = data.csrf_token;   // the token changes at login
```

On a new page load, call `/api/auth/csrf` again. In Jinja forms use
`<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`.
A plain HTML form submit receives JSON back, so submit with `fetch` to stay on the page.

## Authentication

| Method and path | Access | Input | Success output |
|---|---|---|---|
| GET `/api/auth/csrf` | anyone | none | `{csrf_token}` |
| POST `/api/auth/register` | anyone | `full_name`, `email`, `password` (8-128, letter and number) | 201 `{user}`; role is always `staff` |
| POST `/api/auth/login` | anyone | `email`, `password` | `{user, csrf_token}` |
| POST `/api/auth/logout` | logged in | none | `{message}` |
| GET `/api/auth/me` | logged in | none | `{user}` |
| GET `/api/users` | admin | none | `{users}` |
| PATCH `/api/users/<id>/role` | admin | `role`: admin, pharmacist, staff | `{user}` |

`user` = `{id, full_name, email, role, created_at}`.

## Patients and prescriptions

All need login. Deleting a patient needs `pharmacist` or `admin`.

| Method and path | Input | Success output |
|---|---|---|
| GET `/api/patients?q=` | name or patient code | `{patients, total, limit, offset}` |
| POST `/api/patients` | patient fields | 201 `{patient}` |
| GET `/api/patients/<id>` | | `{patient}` |
| PUT or PATCH `/api/patients/<id>` | any patient fields (only those sent change) | `{patient}` |
| DELETE `/api/patients/<id>` | | `{message}`; also removes their records and uploads |
| GET `/api/patients/<id>/profile` | | `{patient, prescriptions, adherence_records, prior_authorizations, reviews}` |
| GET `/api/patients/<id>/medication-history` | | `{history}`: prescriptions, each with `refills` |
| POST `/api/patients/<id>/prescriptions` | `medicine_id` (required), `dosage`, `frequency`, `start_date`, `end_date`, `status` | 201 `{prescription}` |
| PATCH `/api/prescriptions/<id>` | any of the fields above | `{prescription}` |
| POST `/api/patients/<id>/prescriptions/upload` | multipart field `file`: PNG, JPG or PDF | 201 `{prescription}` with status `pending_ocr` |
| GET `/api/prescriptions/<id>/file` | | the uploaded file |

Patient fields: `patient_code`\*, `full_name`\*, `date_of_birth`\*, `gender`\* (female, male, other),
`phone`, `email`, `allergies`, `formulary_plan_id`. (\* required)

`status`: `pending_ocr`, `active` (default), `completed`, `cancelled`.

## Medicines

| Method and path | Input | Success output |
|---|---|---|
| GET `/api/medicines?q=` | brand or generic name | `{medicines, total, limit, offset}` |
| POST `/api/medicines` | `name`\*, `generic_name`\*, `strength`\*, `form`\*, `manufacturer`, `unit_price` | 201 `{medicine}` |
| GET `/api/medicines/<id>` | | `{medicine}` |
| PUT or PATCH `/api/medicines/<id>` | any medicine fields | `{medicine}` |
| DELETE `/api/medicines/<id>` (pharmacist, admin) | | `{message}`, or 409 if stock, prescriptions or formulary rows use it |

## Dashboard (login required)

| Method and path | Output |
|---|---|
| GET `/api/dashboard/summary` | `{total_patients, total_medicines, active_prescriptions, patients_requiring_attention, pending_reviews, upcoming_refills, expiring_medicines, expired_batches}` |
| GET `/api/dashboard/adherence` | `{overall_percent, labels, values}`; `overall_percent` is null without data |
| GET `/api/dashboard/activities` | `{activities}`: latest 20 |

Definitions (change in `config.py`):
- Attention: adherence below 80% over 30 days, or a pending review, or an overdue refill.
- Upcoming refill: not yet refilled and due within 7 days.
- Expiring medicine: a batch in stock expiring within 90 days.

## Notifications (login required; each user sees only their own)

| Method and path | Input | Success output |
|---|---|---|
| GET `/api/notifications?unread=1` | | `{notifications, unread_count}` |
| GET `/api/notifications/history` | | `{notifications}` including deleted ones |
| POST `/api/notifications` | `title`\*, `message`\*, `category` (general, refill, adherence, expiry, review), `patient_id`, `user_id` (others: pharmacist or admin) | 201 `{notification}` |
| PATCH `/api/notifications/<id>/read` | | `{notification}` |
| DELETE `/api/notifications/<id>` | | `{message}` (kept in history) |

## Reports (login required)

GET `/api/reports/<kind>?format=json|csv|pdf`, where `kind` is `patients`, `medicines`,
`adherence` or `inventory`. `patient_id` works for `patients` and `adherence`.
JSON output is `{title, columns, rows}`; CSV and PDF download as attachments.
PDF uses a basic Latin font, so Tamil or other scripts will not display in PDFs.

## For Gomathee and Harshi (Python interface)

Import from `services/data_access.py`. Call inside a request or `with app.app_context():`.
Invalid input raises `ApiError`, which Flask turns into a JSON error.

| Owner | Functions |
|---|---|
| Shared | `get_patient(id)`, `get_medicine(id)`, `get_prescriptions(patient_id=None, status=None)` |
| Gomathee | `save_ocr_result(prescription_id, ocr_text, medicine_id=None, dosage=None, frequency=None)`, `save_inventory_batch(medicine_id, batch_number, quantity, expiry_date, reorder_level=10)`, `get_inventory(medicine_id=None)` |
| Harshi | `save_adherence_record(prescription_id, record_date, scheduled_doses, taken_doses)`, `get_adherence_records(patient_id=None)`, `save_refill_record(prescription_id, due_date, quantity, refilled_date=None)` |
| Harshi | `create_formulary_plan(name, provider)`, `get_formulary_plans()`, `save_formulary_entry(plan_id, medicine_id, tier, copay, requires_prior_auth=False)`, `get_formulary_entries(plan_id)` |
| Harshi | `create_prior_authorization(patient_id, medicine_id, plan_id, notes=None)`, `decide_prior_authorization(id, "approved"/"denied")`, `get_prior_authorizations(patient_id=None)`, `create_review(patient_id, prescription_id=None, notes=None)`, `complete_review(review_id, reviewer_id, notes=None)` |

These functions do not check who is logged in. Your routes must use
`@login_required` or `@role_required(...)` from `routes/auth.py`.

Uploads are stored in `instance/uploads` (`UPLOAD_FOLDER`). For OCR, find rows with
`get_prescriptions(status="pending_ocr")`, then open
`services.storage.upload_path(row["upload_filename"])`. A person confirms the result by
PATCHing the status to `active`.

Add your routes in your own blueprint file and register it in the loop in `app.py`.

To supply your own report rows:

```python
app.extensions["report_providers"]["adherence"] = my_adherence_rows   # f(patient_id)
app.extensions["report_providers"]["inventory"] = my_inventory_rows   # f()
```

Each returns a list of dictionaries. Adherence keys: `patient_name, record_date, scheduled_doses,
taken_doses`. Inventory keys: `medicine_name, strength, batch_number, quantity, reorder_level, expiry_date`.
