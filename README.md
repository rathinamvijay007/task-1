# EduIntel academic dashboard

EduIntel serves a React teacher portal and FastAPI API from the same origin. Use Node 24 and Python 3.12 on Windows.

## Install a fresh checkout

Run these commands in PowerShell. Skip installation when using the prepared workspace.

```powershell
Set-Location "C:\Users\Sriram\Documents\student dashboard\task-1"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd ci
npm.cmd run build
```

## Start the website

```powershell
Set-Location "C:\Users\Sriram\Documents\student dashboard\task-1"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [EduIntel](http://127.0.0.1:8000). Run `npm.cmd run build` again after frontend changes. For development, use `npm.cmd run dev` in a second terminal and open http://localhost:5173.

The local Demo Login uses an isolated SQLite database with 10 fictional students in Section A and 150 historical results. Do not upload personal information there. Sections B and C remain empty until the signed-in account has records in those sections. Real teachers see only assigned classes. Advisors have read-only access. For a fresh installation, create an administrator with `.\.venv\Scripts\python.exe -m backend.auth admin EMAIL`, then provision classes, policies and user assignments through the existing administrative API. All write requests require the X-EduIntel header set to 1.

## Teacher workflow

Select Overall or a section. View Class opens a searchable register with 20 rows per page. Select a student from the podium or register to review biodata, scores, past semesters and predictions. The chat button opens the academic assistant. Its history is local to the current section and profile.

- Download a CSV or Excel template from Import / Export. Use the first worksheet and header row, up to 5 MB and 5,000 data rows. Choose one assigned class and semester per file. Use text cells for register numbers with leading zeros.
- Supply Register number, Student name and Section for every row. For results, supply Subject code, Subject and at least one score with its matching maximum. Repeat the student on separate subject rows. A blank score is skipped, AB records an absence and zero is a graded score. Leave subject and exam columns empty for biodata-only rows.
- Map headers, review the sample and warnings, validate any mapping changes, then confirm. Confirmation revalidates the file, mapping and class revision. Existing results and conflicting profile fields are rejected. Demo imports are limited to existing fictional students and subjects.
- Export Data downloads actual CSV or XLSX records in scope, including all matching semesters. Profile exports use the displayed semester. Keep exported biodata private. Historical templates in datasets/demo and templates use the legacy importer.

## Calculation rules

The existing schema is sufficient. Internal IDs 1 and 2 represent CIA 1 and CIA 2. ID 51 is reserved for SEM outside the legacy 0–50 range. Foundation and other internals remain stored and excluded from dashboard results. No historical rows are relabelled as SEM.

The dashboard uses the latest numeric semester per department, programme and register number within the selection. Use consistent register numbers and numeric semester identifiers. Each exam percentage averages graded subject percentages (100 × score / maximum). Class exam cards average those student percentages. Overall percentages use the first three class policy weights in CIA 1, CIA 2, SEM order, renormalized over available results. Missing weights default to equal weight. Subject charts use available normalized marks. Missing and absent marks are excluded.

Rankings, distribution and overall pass/fail require every exam with graded data in the selection and every subject graded for that exam in the student's class. Introducing a partial exam can reduce the ranked count. Ties use register order. Pass/fail applies the stored class percentage threshold only where present. SEM failures in chat use complete SEM results.

Predictions are calculated on demand and never saved as marks. The latest semester needs at least two previous graded observations per predicted subject code. Earlier authorized semesters can contribute. The existing damped trend extrapolates the last change using the class damping parameter and bounds results to 0–100%. With five or more earlier walk-forward comparisons, the lowest historical MAE selects between this trend, the last score and a 1:2 weighted average. These are model selection scores, not independent future accuracy estimates. Configured maxima convert percentages to marks. A missing maximum leaves a percentage only. No confidence ranges are inferred.

For the supplied fictional data, using foundation and CIA 1 to predict CIA 2 across 50 subject records gave the following results. No SEM validation data exists in the seed.

| Method | MAE in percentage points | RMSE | R² |
| --- | ---: | ---: | ---: |
| Damped trend | 3.22 | 4.43 | 0.957 |
| Last score | 5.36 | 6.39 | 0.910 |
| Weighted average | 6.81 | 7.84 | 0.864 |

## Configuration

Keep existing .env files private. The server reads process variables, root .env and backend/.env. DATABASE_URL defaults to sqlite:///eduintel.db. Startup runs the existing idempotent schema initialization. Set JWT_SECRET to a private random value of at least 32 characters for persistent sessions. Outside local development use APP_ENV=production, DEMO_MODE=false, SECURE_COOKIE=1 and HTTPS. Back up existing databases before deployment.

[Gemini configuration and data handling](docs/gemini_integration.md) describe the optional explanation service. Numerical answers are computed by Python even if the provider is unavailable.

## Verify

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd run build
npx.cmd playwright install chromium --only-shell
npm.cmd test -- --workers=2
```

Tests use temporary databases and simulated provider responses.

## Student access

Select Arjun Kumar under Student demo to view the same CSE001 enrollment as the demo teacher. The fictional login is arjun@eduintel.demo with password ArjunDemo@123. The teacher demo remains separate. The student sees only their enrollment, predictions, review suggestions and section standings showing only names and overall percentages for the top three, the student and the person immediately ahead.

Startup adds the student_logins table without modifying existing enrollments. To provision an institutional student, verify the internal student row ID in the assigned class and run the following command with the correct email and numeric row ID. The command prompts for a password. The shared sign-in form routes accounts by role.

    .\.venv\Scripts\python.exe -m backend.auth student EMAIL STUDENT_ROW_ID

Each student account links to one enrollment. No class grants are required.
