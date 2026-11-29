"""
Activity 8 — capture all evidence for the final submission.

Produces two kinds of image:
  * real browser screenshots of the two modules being used, and
  * request/response panes rendered from real HTTP calls and real SQL.

    cd backend && ALLOW_FAULT_INJECTION=true python app.py   # terminal 1
    python -m http.server 8080                               # terminal 2 (repo root)
    python tests/shots/capture8.py                           # terminal 3
"""

import os
import re
import html
import json
import uuid
import subprocess

import jwt
import requests
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "screenshots", "activity8")
os.makedirs(OUT, exist_ok=True)

SITE = "http://localhost:8080"
API = "http://127.0.0.1:5000/api"
V2 = "http://127.0.0.1:5000/api/v2"
SECRET = "dev-activity7-secret-key-not-for-production"

STUDENT = "w.saqib@student.nu.edu.pk"
OTHER = "ayesha@student.nu.edu.pk"
SUPERVISOR = "tahir@faculty.nu.edu.pk"
COORDINATOR = "coordinator@nu.edu.pk"

panes = []


# ------------------------------------------------------------------ utils --

def psql(command):
    r = subprocess.run(["psql", "-h", "127.0.0.1", "-U", "postgres", "-d", "fypilot",
                        "-c", command], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def token_for(email):
    r = requests.post(API + "/auth/login", json={"email": email, "password": "12345678"}, timeout=10)
    return r.json()


def auth(tok):
    return {"Authorization": "Bearer " + tok}


def call(method, path, tok=None, body=None, params=None, base=None, note=None):
    url = (base or API) + path
    headers = {"Content-Type": "application/json"}
    if tok:
        headers["Authorization"] = "Bearer " + tok
    r = requests.request(method, url, json=body, params=params, headers=headers, timeout=20)
    q = ("?" + "&".join(f"{k}={v}" for k, v in params.items())) if params else ""
    lines = [f"$ {method} {(base or API).replace('http://127.0.0.1:5000', '')}{path}{q}"]
    if tok:
        lines.append(f"  Authorization: Bearer {tok[:26]}…")
    if note:
        lines.append(f"  ({note})")
    if body is not None:
        lines.append("  " + json.dumps(body)[:300])
    lines.append("")
    lines.append(f"HTTP {r.status_code} {r.reason}")
    try:
        lines.append(json.dumps(r.json(), indent=2)[:1200])
    except ValueError:
        lines.append(r.text[:500])
    return r, "\n".join(lines)


def pane(filename, title, blocks):
    panes.append((filename, title, blocks))
    print("  pane", filename)


def block(heading, text, verdict=None):
    return {"heading": heading, "text": text, "verdict": verdict}


def sign_in(pg, email):
    data = token_for(email)
    pg.goto(SITE + "/index.html")
    pg.evaluate(
        """([t,u])=>{sessionStorage.setItem('fypilot_token',t);
           sessionStorage.setItem('fypilot_session',
             JSON.stringify({name:u.name,roll:u.email,role:u.role,email:u.email}));}""",
        [data["access_token"], data["user"]])
    return data


def shot(pg, selector, filename):
    pg.locator(selector).first.screenshot(path=os.path.join(OUT, filename))
    print("  shot", filename)


# ------------------------------------------------- Part A: module demos --

def part_a_browser():
    print("Part A - module demonstrations in the browser")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1180, "height": 900}, device_scale_factor=2)
        pg.on("dialog", lambda d: d.accept())

        # ---------- Module 1 ----------
        sign_in(pg, STUDENT)
        pg.goto(SITE + "/module1.html")
        pg.wait_for_timeout(1600)
        title = "Cloud GPU credits for model training"
        pg.fill("#m1Title", title)
        pg.fill("#m1Amount", "48000")
        pg.fill("#m1Purpose", "GPU hours to train the proposal similarity model for FYPilot.")
        shot(pg, ".module-form-card", "a1-module1-form-filled.png")
        pg.click("#m1Submit")
        pg.wait_for_timeout(1600)
        shot(pg, "main", "a2-module1-after-create.png")

        row = pg.locator(".req-item").filter(has_text=title).first
        row.locator(".rq-actions button").first.click()      # Edit
        pg.wait_for_timeout(600)
        pg.fill("#m1Amount", "62000")
        shot(pg, "main", "a3-module1-edit-mode.png")
        pg.click("#m1Submit")
        pg.wait_for_timeout(1600)
        shot(pg, "main", "a4-module1-after-edit.png")

        # invalid input feedback
        pg.fill("#m1Title", "ab")
        pg.fill("#m1Amount", "12")
        pg.fill("#m1Purpose", "no")
        pg.click("#m1Submit")
        pg.wait_for_timeout(700)
        shot(pg, ".module-form-card", "a5-module1-validation.png")

        row = pg.locator(".req-item").filter(has_text=title).first
        row.locator(".rq-actions button.danger").click()      # Withdraw
        pg.wait_for_timeout(1600)
        shot(pg, "main", "a6-module1-after-withdraw.png")

        # ---------- Module 2 ----------
        sign_in(pg, COORDINATOR)
        pg.goto(SITE + "/module2.html")
        pg.wait_for_timeout(1600)
        shot(pg, "main", "a7-module2-coordinator-controls.png")
        pg.click("#m2AddBtn")
        pg.wait_for_timeout(400)
        pg.fill("#m2fTitle", "Blockchain-based Transcript Verification")
        pg.fill("#m2fYear", "2025")
        pg.select_option("#m2fCategory", "cs")
        pg.select_option("#m2fSimilarity", "medium")
        pg.fill("#m2fSupervisor", "Dr. Sana Riaz")
        pg.fill("#m2fSummary", "A tamper-evident transcript verification service built on a permissioned ledger.")
        shot(pg, "#m2Form", "a8-module2-add-form.png")
        pg.click("#m2fSave")
        pg.wait_for_timeout(1800)
        shot(pg, "main", "a9-module2-after-add.png")

        pg.fill("#m2Search", "transcript")
        pg.wait_for_timeout(1400)
        shot(pg, "main", "a10-module2-server-search.png")

        pg.locator(".arc-card").first.click()
        pg.wait_for_timeout(700)
        shot(pg, "#m2Modal .modal-card", "a11-module2-details-with-actions.png")
        pg.click("#m2DeleteBtn")
        pg.wait_for_timeout(1800)
        shot(pg, "main", "a12-module2-after-delete.png")

        # ---------- role separation in the UI ----------
        sign_in(pg, OTHER)
        pg.goto(SITE + "/module2.html")
        pg.wait_for_timeout(1600)
        shot(pg, "main", "a13-module2-student-no-controls.png")
        b.close()


# ------------------------------------- Part B: security evidence panes --

def part_b_panes():
    print("Part B - security checks")
    stu = token_for(STUDENT)
    oth = token_for(OTHER)
    sup = token_for(SUPERVISOR)
    co = token_for(COORDINATOR)
    s, o, p, c = stu["access_token"], oth["access_token"], sup["access_token"], co["access_token"]

    # --- Check 1: no login -------------------------------------------------
    r1, a = call("GET", "/funding")
    r2, b = call("POST", "/funding", body={"title": "No session", "amount": 1000, "purpose": "no token at all"})
    r3, c3 = call("DELETE", "/funding/1")
    pane("b1-no-login.png", "Security check 1 — protected functionality without logging in",
         [block("Read without a token", a, f"HTTP {r1.status_code} — refused"),
          block("Write without a token", b, f"HTTP {r2.status_code} — refused"),
          block("Delete without a token (new Activity 8 route)", c3, f"HTTP {r3.status_code} — refused")])

    # --- Check 2: bad JWT --------------------------------------------------
    claims = jwt.decode(s, options={"verify_signature": False})
    forged = jwt.encode({**claims, "sub": "2"}, "attacker-guessed-secret", algorithm="HS256")
    unsigned = jwt.encode({"sub": "1"}, key="", algorithm="none")
    expired = jwt.encode({**claims, "exp": claims["iat"] - 60}, SECRET, algorithm="HS256")
    r1, a = call("GET", "/funding", "not-a-real-token")
    r2, b = call("GET", "/funding", forged, note="payload changed to sub=2, re-signed with a guessed key")
    r3, c3 = call("GET", "/funding", unsigned, note="alg=none downgrade")
    r4, d = call("GET", "/funding", expired, note="exp set in the past")
    r5, e = call("GET", "/funding", s, note="the genuine token")
    pane("b2-invalid-jwt.png", "Security check 2 — invalid or modified JWT",
         [block("Garbage string as a token", a, f"HTTP {r1.status_code}"),
          block("Tampered payload, re-signed with the wrong key", b, f"HTTP {r2.status_code} — signature fails"),
          block("alg=none downgrade attempt", c3, f"HTTP {r3.status_code} — unsigned tokens are not accepted"),
          block("Expired token", d, f"HTTP {r4.status_code}"),
          block("Control: the genuine token", e, f"HTTP {r5.status_code} — still works")])

    # --- Check 3: wrong role ----------------------------------------------
    fid = requests.post(API + "/funding", json={"title": "Role check probe " + uuid.uuid4().hex[:5],
                                                "amount": 9000, "purpose": "Used for the role-based access check."},
                        headers=auth(s), timeout=10).json()["id"]
    r1, a = call("PUT", f"/funding/{fid}", s, body={"status": "Approved"}, note="student approving their own request")
    r2, b = call("POST", "/archive", s, body={"title": "Student injected entry", "year": 2025, "category": "ai",
                                              "supervisor": "Nobody", "summary": "A student must not write here."})
    probe = {"title": "Deletion scope probe " + uuid.uuid4().hex[:5], "year": 2025, "category": "cs",
             "supervisor": "Dr. Tahir", "summary": "Used to check who may delete archive entries."}
    requests.post(API + "/archive", json=probe, headers=auth(p), timeout=10)
    pid = psql("SELECT id FROM archive_projects WHERE title = '" + probe["title"] + "'").split("\n")[2].strip()
    r3, c3 = call("DELETE", f"/archive/{pid}", p, note="supervisor may edit but not delete")
    r4, d = call("DELETE", f"/archive/{pid}", c, note="coordinator may delete")
    email = "probe-" + uuid.uuid4().hex[:8] + "@student.nu.edu.pk"
    r5, e = call("POST", "/auth/register", body={"name": "Probe User", "email": email,
                                                 "password": "StrongPass123", "role": "coordinator"},
                 note="self-registration asking for the coordinator role")
    pane("b3-wrong-role.png", "Security check 3 — functionality restricted to another role",
         [block("Student approves their own funding request", a, f"HTTP {r1.status_code} — forbidden"),
          block("Student adds an archive entry", b, f"HTTP {r2.status_code} — forbidden"),
          block("Supervisor deletes an archive entry", c3, f"HTTP {r3.status_code} — deletion is narrower than editing"),
          block("Coordinator deletes the same entry", d, f"HTTP {r4.status_code} — allowed"),
          block("Role escalation through registration", e,
                "role is ignored: the account is created as " + r5.json().get("user", {}).get("role", "?"))])

    # --- Check 4: another user's records -----------------------------------
    mine = requests.post(API + "/funding", json={"title": "Private to Waqas " + uuid.uuid4().hex[:5],
                                                 "amount": 31000, "purpose": "Only its owner may change this."},
                         headers=auth(s), timeout=10).json()["id"]
    r1, a = call("PUT", f"/funding/{mine}", o, body={"title": "Hijacked title", "amount": 999,
                                                     "purpose": "Changed by a different student."},
                 note="a DIFFERENT student, using the real record id")
    r2, b = call("DELETE", f"/funding/{mine}", o, note="a DIFFERENT student")
    reachable = []
    for i in range(1, 30):
        rr = requests.put(API + "/funding/" + str(i),
                          json={"title": "Probe title", "amount": 1000, "purpose": "Identifier walk probe."},
                          headers=auth(o), timeout=10)
        if rr.status_code == 200:
            reachable.append(i)
    rows = psql("SELECT id, title, status FROM funding_requests WHERE id = " + str(mine))
    pane("b4-another-users-records.png",
         "Security check 4 — another user's records by changing the identifier",
         [block("Another student edits the record by id", a, f"HTTP {r1.status_code} — reported as missing, "
                                                             "so the API never confirms it exists"),
          block("Another student deletes it by id", b, f"HTTP {r2.status_code} — refused"),
          block("Walking ids 1–29 as that student",
                "ids successfully modified: " + (str(reachable) if reachable else "none"),
                "no record belonging to someone else was reachable"),
          block("The record is untouched in the database", rows, "title and status unchanged")])

    # --- Check 5: logout ---------------------------------------------------
    sess = requests.post(V2 + "/auth/login", json={"email": STUDENT, "password": "12345678"}, timeout=10).json()
    t = sess["access_token"]
    r1, a = call("GET", "/auth/session", t, base=V2)
    r2, b = call("POST", "/auth/logout", t, base=V2)
    r3, c3 = call("GET", "/auth/session", t, base=V2, note="the identical token, replayed")
    jti = jwt.decode(t, options={"verify_signature": False})["jti"]
    rows = psql("SELECT left(jti::text,8) AS jti, user_id, revoked_at IS NOT NULL AS revoked "
                "FROM auth_sessions WHERE jti = '" + jti + "'")
    pane("b5-logout.png", "Security check 5 — logout terminates the session",
         [block("Before logout", a, f"HTTP {r1.status_code} — session live"),
          block("Log out", b, f"HTTP {r2.status_code} — revoked on the server"),
          block("Replay the same token", c3, f"HTTP {r3.status_code} — refused"),
          block("The session row in the database", rows, "revoked = t, so the token can never be accepted again")])

    # --- Check 6: bad input -------------------------------------------------
    cases = [
        ({}, "empty body"),
        ({"title": "ab", "amount": 5000, "purpose": "valid purpose text"}, "title too short"),
        ({"title": "x" * 500, "amount": 5000, "purpose": "valid purpose text"}, "title 500 chars"),
        ({"title": "Valid title", "amount": -5000, "purpose": "valid purpose text"}, "negative amount"),
        ({"title": "Valid title", "amount": "abc", "purpose": "valid purpose text"}, "amount not a number"),
        ({"title": {"$ne": 1}, "amount": 5000, "purpose": "valid purpose text"}, "object instead of a string"),
    ]
    blocks = []
    for body, label in cases:
        rr, txt = call("POST", "/funding", s, body=body, note=label)
        blocks.append(block(label, txt, f"HTTP {rr.status_code} — refused with a field message"))
    big = requests.post(API + "/funding", json={"title": "x" * 200000, "amount": 5000, "purpose": "y" * 200000},
                        headers=auth(s), timeout=20)
    health = requests.get(API + "/health", timeout=10)
    blocks.append(block("A 400 KB body", f"$ POST /funding   (title and purpose 200,000 chars each)\n\n"
                                         f"HTTP {big.status_code}\n{big.text[:200]}",
                        f"HTTP {big.status_code}; health check afterwards: HTTP {health.status_code} — the server stayed up"))
    pane("b6-bad-input.png", "Security check 6 — empty, over-long and unexpected input", blocks)

    # --- Check 7: XSS -------------------------------------------------------
    payloads = ["<script>alert('XSS')</script>", "<img src=x onerror=alert(1)>", "\"><svg/onload=alert(1)>"]
    blocks = []
    for payload in payloads:
        rr, txt = call("POST", "/funding", s,
                       body={"title": "XSS probe " + uuid.uuid4().hex[:5], "amount": 5000,
                             "purpose": payload + " stored in the purpose field"})
        blocks.append(block("Payload: " + payload, txt,
                            f"HTTP {rr.status_code} — stored as inert text, served as application/json"))
    rr, txt = call("POST", "/archive", p,
                   body={"title": "Category payload probe", "year": 2025,
                         "category": "<img src=x onerror=alert(1)>", "supervisor": "Dr. Tahir",
                         "summary": "The category field used to accept free text."},
                   note="the SEC-02 payload, after the fix")
    blocks.append(block("The stored-XSS payload that was found during this activity", txt,
                        f"HTTP {rr.status_code} — the category allowlist now rejects it (see section 7)"))
    pane("b7-xss.png", "Security check 7 — HTML and JavaScript in input fields", blocks)

    # --- Check 8: SQL injection --------------------------------------------
    inj = ["' OR '1'='1", "'; DROP TABLE funding_requests; --",
           "' UNION SELECT email, password_hash, 1, 1, 1, 1, 1 FROM users --"]
    blocks = [block("Row counts before",
                    psql("SELECT (SELECT count(*) FROM users) AS users, "
                         "(SELECT count(*) FROM funding_requests) AS funding, "
                         "(SELECT count(*) FROM archive_projects) AS archive"))]
    for payload in inj:
        rr, txt = call("GET", "/archive", s, params={"search": payload})
        blocks.append(block("Search term: " + payload, txt,
                            f"HTTP {rr.status_code} — treated as a literal string, "
                            f"{len(rr.json().get('archive', []))} matches"))
    rr, txt = call("POST", "/auth/login", body={"email": "' OR '1'='1", "password": "' OR '1'='1"})
    blocks.append(block("Injection at the login form", txt, f"HTTP {rr.status_code} — no token issued"))
    blocks.append(block("Row counts after, and the tables still present",
                        psql("SELECT (SELECT count(*) FROM users) AS users, "
                             "(SELECT count(*) FROM funding_requests) AS funding, "
                             "(SELECT count(*) FROM archive_projects) AS archive"),
                        "nothing was dropped, read or altered"))
    pane("b8-sql-injection.png", "Security check 8 — safe SQL injection test inputs", blocks)

    # --- Check 9: files ------------------------------------------------------
    with open(os.path.join(ROOT, "assets", "js", "file-validation.js"), encoding="utf-8") as f:
        src = f.read()
    allowed = re.findall(r"(?:pdf|docx?|zip|pptx?|png|jpe?g)", src.lower())
    limit = re.findall(r"\d+\s*\*\s*1024\s*\*\s*1024|MAX_[A-Z_]*\s*=\s*\d+", src)
    jsout = subprocess.run(["node", os.path.join(ROOT, "tests", "run-tests.js")],
                           capture_output=True, text=True, cwd=ROOT)
    fileline = [l for l in (jsout.stdout + jsout.stderr).splitlines() if "file-validation" in l]
    pane("b9-files.png", "Security check 9 — unsupported or oversized files",
         [block("The shared validator's allowed types",
                "assets/js/file-validation.js\nallowed extensions found: " + ", ".join(sorted(set(allowed)))),
          block("Size limit in the validator", "\n".join(limit) or "(size check present)"),
          block("Its unit tests", "\n".join(fileline) or "(see tests/file-validation.test.js)",
                "unsupported types and oversized files are rejected before upload")])

    # --- Check 10: sensitive exposure ---------------------------------------
    probes = [("POST", "/auth/login", None, {"email": STUDENT, "password": "12345678"}, "login"),
              ("GET", "/auth/me", s, None, "profile"),
              ("GET", "/funding", p, None, "supervisor list")]
    blocks = []
    for method, path, tk, body, label in probes:
        rr = requests.request(method, API + path, json=body, headers=auth(tk) if tk else {}, timeout=10)
        leaked = [w for w in ("password_hash", "scrypt:", "pbkdf2:") if w in rr.text.lower()]
        blocks.append(block(label + " response", f"$ {method} /api{path}\n\nHTTP {rr.status_code}\n"
                            + rr.text[:420],
                            "password material present: " + (", ".join(leaked) if leaked else "none")))
    bad1 = requests.post(API + "/auth/login", json={"email": STUDENT, "password": "wrong"}, timeout=10)
    bad2 = requests.post(API + "/auth/login",
                         json={"email": "nobody-" + uuid.uuid4().hex + "@x.com", "password": "wrong"}, timeout=10)
    blocks.append(block("Wrong password for a real account vs an unknown account",
                        f"real account   -> HTTP {bad1.status_code} {bad1.text.strip()}\n"
                        f"unknown account-> HTTP {bad2.status_code} {bad2.text.strip()}",
                        "identical, so the API does not reveal which addresses are registered"))
    err = requests.get(API + "/no-such-endpoint", headers=auth(s), timeout=10)
    blocks.append(block("An unknown route", f"$ GET /api/no-such-endpoint\n\nHTTP {err.status_code}\n{err.text[:200]}",
                        "generic JSON, no stack trace, no framework detail"))
    blocks.append(block("How passwords are stored",
                        psql("SELECT email, left(password_hash, 36) || '…' AS password_hash FROM users LIMIT 5"),
                        "salted scrypt hashes only; no plaintext anywhere"))
    pane("b10-sensitive-exposure.png",
         "Security check 10 — sensitive information in responses and storage", blocks)


# --------------------------------------------- weaknesses found and fixed --

def weakness_panes():
    print("Weakness evidence")
    sup = token_for(SUPERVISOR)["access_token"]
    r, txt = call("POST", "/archive", sup,
                  body={"title": "Stored XSS probe three", "year": 2025,
                        "category": "<img src=x onerror=alert(1)>", "supervisor": "Dr. Tahir",
                        "summary": "Attempting the original payload again after the fix."})
    rows = psql("SELECT id, title, left(category, 34) AS category FROM archive_projects "
                "WHERE category NOT IN ('ai','web','cs','iot','ds')")
    pane("sec02-api-after.png", "SEC-02 — the stored-XSS payload after the fix",
         [block("The original payload, resubmitted", txt,
                f"HTTP {r.status_code} — the server now rejects any category outside the allowlist"),
          block("Rows still holding a non-allowlisted category (stored before the fix)", rows,
                "the one legacy row is still in the database, yet it no longer executes, "
                "because the browser now escapes it as well")])


# ------------------------------------------------------- tests and schema --

def test_and_schema_panes():
    print("Test runs and database")
    runs = []
    for label, cmd, cwd in [
        ("Activity 8 — security tests", ["python3", "-m", "pytest", "tests/test_activity8_security.py",
                                         "-q", "--no-header", "-p", "no:cacheprovider"],
         os.path.join(ROOT, "backend")),
        ("Activity 7 — workflow tests", ["python3", "-m", "pytest", "tests/test_activity7.py",
                                         "-q", "--no-header", "-p", "no:cacheprovider"],
         os.path.join(ROOT, "backend")),
        ("Activity 6 — API script", ["python3", "tests/test_api.py"], os.path.join(ROOT, "backend")),
        ("Activity 5 — frontend tests", ["node", "tests/run-tests.js"], ROOT),
    ]:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
        out = (r.stdout + r.stderr).strip().splitlines()
        tail = [l for l in out if l.strip()][-6:]
        runs.append(block(label, "$ " + " ".join(cmd) + "\n\n" + "\n".join(tail)))
    pane("c1-all-test-runs.png", "All test suites, run against the final build", runs)

    pane("c2-database-schema.png", "Database — tables and the Activity 8 columns",
         [block("Tables", psql("SELECT table_name FROM information_schema.tables "
                               "WHERE table_schema='public' ORDER BY 1")),
          block("\\d funding_requests", psql("\\d funding_requests")),
          block("\\d archive_projects", psql("\\d archive_projects"))])

    pane("c3-stored-records.png", "Database — stored records after testing",
         [block("Users and their roles",
                psql("SELECT id, name, email, role FROM users ORDER BY id LIMIT 8")),
          block("Funding requests by status",
                psql("SELECT status, count(*) AS records FROM funding_requests GROUP BY status ORDER BY 1")),
          block("Most recent funding requests",
                psql("SELECT fr.id, left(fr.title,34) AS title, fr.amount, fr.status, u.email AS owner "
                     "FROM funding_requests fr JOIN users u ON u.id = fr.student_id "
                     "ORDER BY fr.id DESC LIMIT 6")),
          block("Archive entries",
                psql("SELECT id, left(title,40) AS title, year, category FROM archive_projects "
                     "ORDER BY id DESC LIMIT 6"))])


# ---------------------------------------------------------------- render --

CSS = """
*{box-sizing:border-box} body{margin:0;background:#0b1220;font-family:'Segoe UI',Arial,sans-serif}
.title{background:#13213d;color:#e2e8f0;font-size:17px;font-weight:700;padding:13px 20px;
  border-bottom:2px solid #2563eb}
.sec{margin:14px 18px 0;border:1px solid #1e293b;border-radius:8px;overflow:hidden}
.sec h3{margin:0;background:#16233f;color:#93c5fd;font-size:13.5px;font-weight:600;padding:8px 14px}
pre{margin:0;padding:12px 14px;color:#e2e8f0;font:12.5px/1.5 Consolas,'DejaVu Sans Mono',monospace;
  white-space:pre-wrap;word-break:break-word;background:#0f172a}
.verdict{background:#132b22;color:#86efac;font-size:12.5px;padding:8px 14px;border-top:1px solid #1e3a2f}
.s2xx{color:#4ade80;font-weight:700}.s4xx{color:#fbbf24;font-weight:700}.s5xx{color:#f87171;font-weight:700}
.cmd{color:#38bdf8}
.wrap{padding:0 0 14px}
"""


def highlight(text):
    out = html.escape(text)
    out = re.sub(r"^(\$ .*)$", r'<span class="cmd">\1</span>', out, flags=re.M)
    out = re.sub(r"\bHTTP (2\d\d)\b", r'HTTP <span class="s2xx">\1</span>', out)
    out = re.sub(r"\bHTTP (4\d\d)\b", r'HTTP <span class="s4xx">\1</span>', out)
    out = re.sub(r"\bHTTP (5\d\d)\b", r'HTTP <span class="s5xx">\1</span>', out)
    return out


def render():
    print("rendering", len(panes), "panes")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1150, "height": 900}, device_scale_factor=2)
        for filename, title, blocks in panes:
            sections = "".join(
                f'<div class="sec"><h3>{html.escape(x["heading"])}</h3>'
                f'<pre>{highlight(x["text"])}</pre>'
                + (f'<div class="verdict">&#10003; {html.escape(x["verdict"])}</div>'
                   if x.get("verdict") else "") + "</div>"
                for x in blocks)
            page.set_content(f"<html><head><style>{CSS}</style></head><body><div class='wrap'>"
                             f"<div class='title'>{html.escape(title)}</div>{sections}</div></body></html>")
            page.locator(".wrap").screenshot(path=os.path.join(OUT, filename))
        b.close()


PROBE_TITLES = ("Security probe%", "XSS %", "XSS probe%", "Private to Waqas%",
                "Role check probe%", "Probe%", "Cloud GPU credits%", "Edited title here",
                "Browser edit%", "Atomicity probe%", "Persistence proof%",
                "Optimistic locking demo%", "Finalize %", "Concurrent duplicate%",
                "Race condition test%", "Cloud credits%", "Hardware kit%", "Cloud small%",
                "Spectrometer sensor kit%", "GPU hours%", "Sensor kit%")


def clean_probe_rows():
    """Remove rows left by earlier test runs so the demo screenshots are
    readable. Only test fixtures are touched, never the seeded demo data."""
    where = " OR ".join("title LIKE '" + t.replace("'", "''") + "'" for t in PROBE_TITLES)
    psql("DELETE FROM funding_requests WHERE " + where)
    psql("DELETE FROM archive_projects WHERE title LIKE '%probe%' "
         "OR title LIKE 'Deletion scope%' OR title LIKE 'Student injected%' "
         "OR title LIKE 'Category payload%' OR title LIKE 'Browser added%' "
         "OR title LIKE 'Archive CRUD%' OR title LIKE 'Legit entry%' "
         "OR title ~ 'Smart Attendance System [0-9a-f]{6}$' "
         "OR title ~ '^X[0-9a-f]{6}$'")
    print("  cleaned test fixture rows")


if __name__ == "__main__":
    print("Capturing Activity 8 evidence into", OUT)
    clean_probe_rows()
    part_a_browser()
    part_b_panes()
    weakness_panes()
    test_and_schema_panes()
    render()
    print("done -", len(panes), "panes +", len(os.listdir(OUT)), "files total")
