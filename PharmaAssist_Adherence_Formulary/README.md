# PharmaAssist: Adherence and Formulary Intelligence
Standalone Flask module. All sample data, costs and coverage are **fictional**.

## Run
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python app.py                          # http://127.0.0.1:5001
    python -m unittest discover -s tests
Delete `standalone.db` to reset. Bootstrap and Chart.js load from a CDN.

## Files and main functions
- `services/adherence_engine.py`: `sync`, `record_taken`, `stats`, `summary`
- `services/risk_engine.py`: `assess` (rules in docstring)
- `services/refill_engine.py`: `estimate`, `refills`, `reminders`
- `services/formulary_engine.py`: `search`, `compare`, `report`, `review`
- `services/assistant.py`: `answer`
- `routes/api.py` API; `database.py` schema and seed; `config.py` thresholds

## Calculation rules
- Taken: within 60 min after due (or up to 60 min early). Delayed: later. Missed: not recorded 240 min after due; recording it afterwards makes it delayed.
- Adherence = (taken + delayed) / (taken + delayed + missed). Pending excluded.
- Days left = floor(on hand / (units per dose × doses per day)). Refill by = run-out − 5 days (not before today). Low: 7 days or fewer.
- Risk (14 days): High if <80% or 3 misses in a row; Medium if <90% or one slot missed 3+ times.

## Database
New tables only: `pa_patients, pa_schedules, pa_doses, pa_medicines, pa_prior_auth, pa_reminders`.

## API (prefix `/api/adherence-formulary`; errors are `{"error": "..."}` with 400/404)
| Method and path | Request | Response |
|---|---|---|
| GET /dashboard | | overall, patients, refills, formulary |
| POST /patients | name | 201 {id} |
| POST /schedules | patient_id, medicine, dose, times "08:00,20:00", units_per_dose, on_hand, start_date?, end_date? | 201 {id} |
| POST /doses/{id}/taken | | {status} |
| GET /patients/{id}/report?period=daily,weekly or monthly | | stats, risk, summary, history |
| GET /reminders | | current, history |
| GET /medicines?q= | | list |
| GET /compare?ids=1,2 | | list with extra_cost, same_group |
| GET /prior-auth | | list |
| POST /prior-auth | patient_id, medicine_id | 201 {id} |
| POST /prior-auth/{id}/review | status (pending, approved, denied, more_info), reviewer, note? | {ok} |
| POST /assistant | question, patient_id? | {answer} |

## Integration (check against the real backend first)
1. Add `routes/`, `services/`, `database.py`, `config.py` as a package; rename or adjust imports if the backend already uses these names.
2. `app.config["PA_DB_PATH"] = "<db file>"`; `init_db(path)` (no seed); `app.register_blueprint(bp)`.
3. Frontend: copy `templates/index.html` (rename it), `static/css`, `static/js`, and add a route for it.
4. Dependency: Flask only.
5. Put the backend's authentication and role checks on the blueprint. This module has none, so anyone reaching it can read records and approve requests.
6. Map `pa_patients` to the backend's patient table if one exists. The schema is SQLite-specific.

## Limits
Server local time only. Same-group medicines are dataset groupings, not substitution advice. Reminders are in-app, generated while the app is in use.
