# PharmaAssist: Core Backend

Pharmacy Formulary Optimization and Adherence Assistant (PDL 2).
Flask, SQLite (`sqlite3`), session login. **Use fictional data only.**

## Run on Windows 11

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
flask --app app create-user
python app.py
```

`create-user` asks for a name, email and password and makes your first admin (run it once).
Then open http://127.0.0.1:5001. You will see a short JSON status message:
there are no web pages until the frontend is added.

If PowerShell blocks activation, use Command Prompt, or run
`Set-ExecutionPolicy -Scope Process RemoteSigned` first.

The database is created automatically at `instance\pharmaassist.db` with a little fictional
sample data. To start again, stop the app and delete that file.

## Try the API (PowerShell, second window)

```powershell
$base = "http://127.0.0.1:5001"
$t = (Invoke-RestMethod "$base/api/auth/csrf" -SessionVariable s).csrf_token
$body = @{email="you@example.com"; password="YourPassword1"} | ConvertTo-Json
Invoke-RestMethod "$base/api/auth/login" -Method Post -WebSession $s -ContentType "application/json" -Headers @{"X-CSRFToken"=$t} -Body $body
Invoke-RestMethod "$base/api/dashboard/summary" -WebSession $s
```

## Run the tests

```bat
python -m pytest
```

## Settings (optional)

Copy `.env.example` to `.env`. Without `SECRET_KEY`, a random key is generated in `instance\`.

## Layout

| Path | Purpose |
|---|---|
| `app.py`, `config.py`, `database.py` | setup, settings, schema |
| `routes/` | HTTP endpoints |
| `services/` | validation, uploads, reports, teammate data functions |
| `tests/` | automated tests |

See `BACKEND_API_DOCUMENTATION.md` for endpoints and team integration.

## Limits

For a college demonstration on your own computer, not for real patient data or public hosting.
The login lockout resets when the app restarts.
