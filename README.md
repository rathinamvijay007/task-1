# EduIntel · Individual student analysis

## Run on Windows

Use Python 3.13 and Node 24. For a new checkout run these PowerShell commands in the project folder.

```powershell
cd "C:\task 1"
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
npm.cmd ci
npm.cmd run build
```

For this installed workspace start the server with the following command. FastAPI serves both the built React app and Python API.

```powershell
cd "C:\task 1"
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [EduIntel](http://127.0.0.1:8000). For development use --reload and run `npm.cmd run dev` in a second terminal. Open http://localhost:5173.

## Teacher workflow

Use Demo Login or enter `teacher@eduintel.demo` and `EduIntelDemo@123`. The shared local demo accepts fictional data only. Startup creates a separate persistent SQLite database with the ten supplied fictional profiles and 150 supplied marks. Repeated starts preserve edits. Real faculty accounts only see assigned classes. Provision accounts and classes through the existing administrative API. The command `.\.venv\Scripts\python -m backend.auth admin EMAIL` creates an administrator.

Select a row. Export Data provides a CSV of stored marks or a PDF report. Analyze Marks offers current entry or previous exams. For the original dataset use Internal 3 to add new marks. Choose CSV, Excel or manual input, preview and confirm. Blank marks remain missing, AB means absent. The uploader rejects duplicate results and mismatched profiles. Use the [blank five-subject template](datasets/demo/blank_marks_template.xlsx) or [long template](templates/long.xlsx). The [demo history](datasets/demo/demo_academic_history.xlsx) documents already imported results.

Current submission opens all stored history for that student. Previous Data analyzes the exams you select. Three actions open separate scenario, forecast and risk views. Only the bottom of Statistical Analysis has an academic chat form. Use the contextual back controls to return.

## Configuration

Use .env.example as a guide. Never overwrite an existing .env with the example. Set JWT_SECRET to a private random value of at least 32 characters for persistent sessions. Without it the development server creates a temporary secret. DATABASE_URL defaults to sqlite:///eduintel.db. Use APP_ENV=production, DEMO_MODE=false, SECURE_COOKIE=1 and HTTPS outside development. Keep .env, databases and downloaded reports private. The demo is disabled in production. Docker Compose requires POSTGRES_PASSWORD and JWT_SECRET configured first. Run `docker compose up --build -d` behind HTTPS after staging verification.

Gemini is optional. See [assistant configuration](docs/gemini_integration.md). See [implementation status](IMPLEMENTATION_STATUS.md) for test coverage and limitations.

## Verification

```powershell
.\.venv\Scripts\python -m pytest -q
npm.cmd run build
npx.cmd playwright install chromium --only-shell
npm.cmd test -- --workers=1
```

Tests use isolated databases and simulated provider responses. No paid requests are needed.

## Trying a file

In the fictional workspace select Analyze Current Data and choose CSV or Excel. Download the filled sample for the selected student and upload it directly. CSV Upload also accepts pasted CSV or tab-separated spreadsheet cells including headers. Header row counts from 1. Only confirmation stores results.
