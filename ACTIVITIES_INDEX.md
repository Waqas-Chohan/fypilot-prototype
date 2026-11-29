# FYPilot — Index of Development Activities 1–8 (Final Submission)

**Project:** FYPilot — Intelligent Final Year Project Lifecycle Management Platform
**Group member:** M. Waqas (23F-3041) — single-member group, as recorded in Activity 3
**Course:** Secure Software Development · FAST NUCES Chiniot-Faisalabad
**Repository:** https://github.com/Waqas-Chohan/fypilot-prototype

This index satisfies **Part C** of Final Activity 8: every previous activity is
listed in its updated form, with the files that make it up and what changed for
the final submission.

---

## How to run the whole project

```bash
# 1. Database
createdb fypilot
psql -U postgres -d fypilot -f backend/database_setup.sql

# 2. Backend  (copy backend/.env.example to backend/.env and fill it in)
cd backend
pip install -r requirements.txt
python app.py                 # creates tables if needed and seeds demo users

# 3. Frontend (any static server, from the repository root)
python -m http.server 8080    # then open http://localhost:8080/index.html
```

**Demo accounts** (password `12345678` for all):

| Role | Email |
| --- | --- |
| Student | `w.saqib@student.nu.edu.pk` |
| Student (second owner, for access-control tests) | `ayesha@student.nu.edu.pk` |
| Supervisor | `tahir@faculty.nu.edu.pk` |
| Supervisor (second reviewer) | `sana@faculty.nu.edu.pk` |
| Coordinator | `coordinator@nu.edu.pk` |

---

## Activities 1–8

| # | Activity | Main documents | Code / evidence | Updated for the final submission |
| --- | --- | --- | --- | --- |
| 1 | Frontend prototype and page navigation | `README.md`, `SUBMISSION_REPORT.md` | `index.html`, `login.html`, `dashboard.html`, `assets/` | Navigation still correct after the Activity 8 changes; `[hidden]` CSS fix (SEC-01) applies site-wide |
| 2 | Role-based interfaces and functionality | `ACTIVITY_2_REPORT.md`, `SSD Development Activity 2.pdf` | `roles.html`, `supervisor.html`, `assets/js/roles.js`, `assets/js/supervisor.js` | Coordinator is now a first-class reviewer in the backend as well as the UI |
| 3 | Individually developed modules and integration | `ACTIVITY_3_REPORT.md`, `Development Activity 3 SSD.pdf` | `module1.html` + `assets/js/module1.js`, `module2.html` + `assets/js/module2.js` | **Both modules completed in Activity 8**: edit/withdraw for Module 1, add/edit/delete and server-side search for Module 2 |
| 4 | Service dependency matrix, graph and failure analysis | `ACTIVITY_4_REPORT.md`, `FYPilot_Activity4_Dependency_Mapping_and_Failure_Analysis.docx` | `status.html`, `assets/js/dependency-model.js`, `screenshots/a4-*.png` | Matrix still reflects the deployed components; the live status page runs unchanged |
| 5 | WSES assessment dashboard, calculations and rankings | `ACTIVITY_5_REPORT.docx`, `ACTIVITY_5_REPORT.md` | `assets/js/*`, `tests/*.test.js`, `screenshots/activity5/` | The XSS feedback test was repaired (it needed a session token after Activity 6 added JWTs) — all four frontend suites now pass |
| 6 | Secure coding implementation, testing and improvements | `ACTIVITY_6_REPORT.docx` | `backend/app.py`, `backend/schema.sql`, `backend/tests/test_api.py`, `screenshots/activity6/` | `test_api.py` made re-runnable (it used fixed values and only passed on an empty database); category allowlist added (SEC-02) |
| 7 | Backend, database, authentication, JWT, authorization | `ACTIVITY_7_REPORT.docx` | `backend/workflow.py`, `backend/schema_activity7.sql`, `backend/tests/test_activity7.py`, `supabase`-style SQL, `screenshots/activity7/` | Unchanged and still passing (57 tests); its session API supplies the logout evidence in Activity 8 |
| 8 | **Final completion, security testing and validation** | `ACTIVITY_8_REPORT.docx` | `backend/tests/test_activity8_security.py`, `tests/shots/capture8.py`, `screenshots/activity8/` | This submission |

---

## Test suites and how to run them

| Suite | Command | Result |
| --- | --- | --- |
| Activity 8 — security tests (65) | `cd backend && python -m pytest tests/test_activity8_security.py -v` | all pass |
| Activity 7 — workflow tests (57) | `cd backend && python -m pytest tests/test_activity7.py -v` | all pass |
| Activity 6 — API script | `cd backend && python tests/test_api.py` | all pass |
| Activity 5 — frontend tests | `node tests/run-tests.js` | all pass |

The backend must be running for the first three. For the security suite,
start it with `ALLOW_FAULT_INJECTION=true` so the atomicity test can run.

---

## Database files

| File | Purpose |
| --- | --- |
| `backend/database_setup.sql` | Complete setup: every table, constraint, index and trigger. Verified on an empty database. |
| `backend/database_backup.sql` | `pg_dump` of the working database, including the demo data used in the screenshots. |
| `backend/schema.sql` | Activity 6 core schema (kept separately because the application applies it at start-up). |
| `backend/schema_activity7.sql` | Activity 7 sessions, workflow and audit schema. |

---

## Evidence screenshots

| Folder | Contents |
| --- | --- |
| `screenshots/activity8/` | Final submission: module demonstrations, the ten security checks, weaknesses before and after, test runs, schema and stored records |
| `screenshots/activity7/` | Workflow, sessions, concurrency and audit evidence |
| `screenshots/activity6/` | Secure coding evidence |
| `screenshots/activity5/` | WSES dashboard evidence |
| `screenshots/a4-*.png` | Dependency and failure-analysis evidence |

Every Activity 8 screenshot can be regenerated with
`python tests/shots/capture8.py` while the backend and a static server are
running — each one is produced from a real HTTP call, a real browser session
or a real SQL query.
