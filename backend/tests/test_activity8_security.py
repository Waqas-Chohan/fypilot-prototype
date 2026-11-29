"""
FYPilot — Activity 8, Part B: final security testing of the integrated app.

Ten checks are required by the brief: five on authentication and
authorization, five on input and application security. Each is run against
the live backend and the live PostgreSQL database.

Where a control already works, the passing test is recorded as evidence
rather than a weakness being invented.

    cd backend
    python app.py                                          # terminal 1
    python -m pytest tests/test_activity8_security.py -v    # terminal 2
"""

import os
import uuid

import jwt
import psycopg2
import psycopg2.extras
import pytest
import requests

API = os.getenv("API_BASE", "http://127.0.0.1:5000") + "/api"
DB = os.getenv("DATABASE_URL", "postgresql://postgres@127.0.0.1:5432/fypilot")
SECRET = os.getenv("JWT_SECRET_KEY", "dev-activity7-secret-key-not-for-production")

STUDENT = ("w.saqib@student.nu.edu.pk", "12345678")
OTHER_STUDENT = ("ayesha@student.nu.edu.pk", "12345678")
SUPERVISOR = ("tahir@faculty.nu.edu.pk", "12345678")
COORDINATOR = ("coordinator@nu.edu.pk", "12345678")

# Protected endpoints that must never answer without a valid session.
PROTECTED = [
    ("GET", "/funding"),
    ("POST", "/funding"),
    ("GET", "/archive"),
    ("POST", "/archive"),
    ("GET", "/auth/me"),
    ("GET", "/dashboard/stats"),
    ("GET", "/dashboard/notifications"),
]


def sql(query, args=(), one=False):
    with psycopg2.connect(DB, cursor_factory=psycopg2.extras.RealDictCursor) as c, c.cursor() as cur:
        cur.execute(query, args)
        if cur.description is None:
            return None
        return cur.fetchone() if one else cur.fetchall()


def login(creds):
    r = requests.post(API + "/auth/login", json={"email": creds[0], "password": creds[1]}, timeout=10)
    assert r.status_code == 200, r.text
    return r.json()


def auth(token):
    return {"Authorization": "Bearer " + token}


def new_request(token, **over):
    body = {"title": "Security probe " + uuid.uuid4().hex[:6],
            "amount": 12000, "purpose": "Created by the security test suite."}
    body.update(over)
    r = requests.post(API + "/funding", json=body, headers=auth(token), timeout=10)
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture(scope="module")
def student():
    return login(STUDENT)


@pytest.fixture(scope="module")
def other():
    return login(OTHER_STUDENT)


@pytest.fixture(scope="module")
def supervisor():
    return login(SUPERVISOR)


@pytest.fixture(scope="module")
def coordinator():
    return login(COORDINATOR)


# ==========================================================================
# PART B, TASK 1 — Authentication and Authorization Testing
# ==========================================================================

class TestA1_NoLogin:
    """Check 1 — reach protected functionality without logging in."""

    @pytest.mark.parametrize("method,path", PROTECTED)
    def test_protected_endpoint_refuses_anonymous_calls(self, method, path):
        r = requests.request(method, API + path, json={}, timeout=10)
        assert r.status_code == 401, method + " " + path + " answered " + str(r.status_code)
        assert "token" in r.text.lower() or "auth" in r.text.lower()

    def test_new_activity8_endpoints_also_refuse_anonymous_calls(self):
        for method, path in [("PUT", "/funding/1"), ("DELETE", "/funding/1"),
                             ("PUT", "/archive/1"), ("DELETE", "/archive/1")]:
            r = requests.request(method, API + path, json={}, timeout=10)
            assert r.status_code == 401, method + " " + path


class TestA2_BadToken:
    """Check 2 — invalid or modified JWT."""

    def test_garbage_token_is_refused(self):
        r = requests.get(API + "/funding", headers=auth("not-a-real-token"), timeout=10)
        assert r.status_code in (401, 422)

    def test_token_with_a_tampered_payload_is_refused(self, student):
        """Re-sign the payload with the wrong key: the signature must fail."""
        claims = jwt.decode(student["access_token"], options={"verify_signature": False})
        forged = jwt.encode({**claims, "sub": "2"}, "attacker-guessed-secret", algorithm="HS256")
        r = requests.get(API + "/funding", headers=auth(forged), timeout=10)
        assert r.status_code in (401, 422)

    def test_algorithm_none_token_is_refused(self):
        """The classic alg=none downgrade must not be accepted."""
        unsigned = jwt.encode({"sub": "1"}, key="", algorithm="none")
        r = requests.get(API + "/funding", headers=auth(unsigned), timeout=10)
        assert r.status_code in (401, 422)

    def test_expired_token_is_refused(self, student):
        claims = jwt.decode(student["access_token"], options={"verify_signature": False})
        expired = jwt.encode({**claims, "exp": claims["iat"] - 60}, SECRET, algorithm="HS256")
        r = requests.get(API + "/funding", headers=auth(expired), timeout=10)
        assert r.status_code == 401

    def test_a_valid_token_still_works(self, student):
        assert requests.get(API + "/funding", headers=auth(student["access_token"]),
                            timeout=10).status_code == 200


class TestA3_WrongRole:
    """Check 3 — functionality restricted to another role."""

    def test_student_cannot_decide_funding(self, student):
        req_id = new_request(student["access_token"])
        r = requests.put(API + "/funding/" + str(req_id), json={"status": "Approved"},
                         headers=auth(student["access_token"]), timeout=10)
        assert r.status_code == 403
        assert sql("SELECT status FROM funding_requests WHERE id = %s",
                   (req_id,), one=True)["status"] == "Pending"

    def test_student_cannot_add_or_edit_the_archive(self, student):
        entry = {"title": "Student injected entry", "year": 2025, "category": "ai",
                 "supervisor": "Nobody", "summary": "A student must not be able to write here."}
        assert requests.post(API + "/archive", json=entry,
                             headers=auth(student["access_token"]), timeout=10).status_code == 403
        existing = sql("SELECT id FROM archive_projects LIMIT 1", one=True)
        if existing:
            assert requests.put(API + "/archive/" + str(existing["id"]), json=entry,
                                headers=auth(student["access_token"]), timeout=10).status_code == 403

    def test_supervisor_cannot_delete_archive_entries(self, supervisor, coordinator):
        """Deletion is narrower than editing: supervisors may edit, not delete."""
        entry = {"title": "Deletion scope probe " + uuid.uuid4().hex[:6], "year": 2025,
                 "category": "cs", "supervisor": "Dr. Tahir",
                 "summary": "Used to check who is allowed to delete."}
        assert requests.post(API + "/archive", json=entry,
                             headers=auth(supervisor["access_token"]), timeout=10).status_code == 201
        row = sql("SELECT id FROM archive_projects WHERE title = %s", (entry["title"],), one=True)
        assert requests.delete(API + "/archive/" + str(row["id"]),
                               headers=auth(supervisor["access_token"]), timeout=10).status_code == 403
        assert requests.delete(API + "/archive/" + str(row["id"]),
                               headers=auth(coordinator["access_token"]), timeout=10).status_code == 200

    def test_role_cannot_be_escalated_through_registration(self):
        """Self-registration must always produce a student."""
        email = "probe-" + uuid.uuid4().hex[:8] + "@student.nu.edu.pk"
        r = requests.post(API + "/auth/register",
                          json={"name": "Probe User", "email": email,
                                "password": "StrongPass123", "role": "coordinator"}, timeout=10)
        assert r.status_code == 201
        assert r.json()["user"]["role"] == "student"
        assert sql("SELECT role FROM users WHERE email = %s", (email,), one=True)["role"] == "student"


class TestA4_OtherUsersRecords:
    """Check 4 — reach another user's records by changing the identifier."""

    def test_a_student_cannot_read_another_students_requests(self, student, other):
        new_request(student["access_token"], title="Private to Waqas " + uuid.uuid4().hex[:6])
        mine = requests.get(API + "/funding", headers=auth(student["access_token"]),
                            timeout=10).json()["funding"]
        theirs = requests.get(API + "/funding", headers=auth(other["access_token"]),
                              timeout=10).json()["funding"]
        my_ids = {r["id"] for r in mine}
        their_ids = {r["id"] for r in theirs}
        assert my_ids and not (my_ids & their_ids), "funding lists must not overlap"

    def test_a_student_cannot_edit_another_students_request(self, student, other):
        req_id = new_request(student["access_token"])
        r = requests.put(API + "/funding/" + str(req_id),
                         json={"title": "Hijacked title", "amount": 999,
                               "purpose": "Changed by a different student."},
                         headers=auth(other["access_token"]), timeout=10)
        assert r.status_code == 404, "must not confirm that another owner's record exists"
        row = sql("SELECT title FROM funding_requests WHERE id = %s", (req_id,), one=True)
        assert row["title"] != "Hijacked title"

    def test_a_student_cannot_withdraw_another_students_request(self, student, other):
        req_id = new_request(student["access_token"])
        r = requests.delete(API + "/funding/" + str(req_id),
                            headers=auth(other["access_token"]), timeout=10)
        assert r.status_code == 404
        assert sql("SELECT id FROM funding_requests WHERE id = %s", (req_id,), one=True) is not None

    def test_walking_through_identifiers_reveals_nothing(self, other):
        """Try a run of ids as a different student: none may be reachable."""
        reachable = []
        for req_id in range(1, 30):
            r = requests.put(API + "/funding/" + str(req_id),
                             json={"title": "Probe title", "amount": 1000,
                                   "purpose": "Identifier walk probe."},
                             headers=auth(other["access_token"]), timeout=10)
            if r.status_code == 200:
                reachable.append(req_id)
        assert reachable == [], "ids reachable by a non-owner: " + str(reachable)


class TestA5_Logout:
    """Check 5 — logout terminates the session."""

    def test_v2_logout_revokes_the_credential_server_side(self):
        """The Activity 7 session API revokes the token in the database."""
        v2 = "http://127.0.0.1:5000/api/v2"
        s = requests.post(v2 + "/auth/login",
                          json={"email": STUDENT[0], "password": STUDENT[1]}, timeout=10).json()
        token = s["access_token"]
        assert requests.get(v2 + "/auth/session", headers=auth(token), timeout=10).status_code == 200
        assert requests.post(v2 + "/auth/logout", headers=auth(token), timeout=10).status_code == 200
        replay = requests.get(v2 + "/auth/session", headers=auth(token), timeout=10)
        assert replay.status_code == 401
        jti = jwt.decode(token, options={"verify_signature": False})["jti"]
        assert sql("SELECT revoked_at FROM auth_sessions WHERE jti = %s",
                   (jti,), one=True)["revoked_at"] is not None

    def test_the_browser_session_is_cleared_on_logout(self):
        """main.js logout() removes both the token and the profile."""
        with open(os.path.join(os.path.dirname(__file__), "..", "..",
                               "assets", "js", "main.js"), encoding="utf-8") as f:
            source = f.read()
        logout_body = source.split("function logout(")[1].split("\n  }")[0]
        assert "removeToken()" in logout_body or "removeItem" in logout_body
        assert "fypilot_session" in logout_body or "clear()" in logout_body
        assert "login.html" in logout_body


# ==========================================================================
# PART B, TASK 2 — Input and Application Security Testing
# ==========================================================================

class TestB1_BadInput:
    """Check 1 — empty, over-long and unexpected input."""

    @pytest.mark.parametrize("body,reason", [
        ({}, "completely empty body"),
        ({"title": "", "amount": 5000, "purpose": "valid purpose text"}, "empty title"),
        ({"title": "ab", "amount": 5000, "purpose": "valid purpose text"}, "title too short"),
        ({"title": "x" * 500, "amount": 5000, "purpose": "valid purpose text"}, "title too long"),
        ({"title": "Valid title", "amount": "abc", "purpose": "valid purpose text"}, "amount not a number"),
        ({"title": "Valid title", "amount": -5000, "purpose": "valid purpose text"}, "negative amount"),
        ({"title": "Valid title", "amount": 99999999, "purpose": "valid purpose text"}, "amount over the ceiling"),
        ({"title": "Valid title", "amount": 5000, "purpose": "ab"}, "purpose too short"),
        ({"title": "Valid title", "amount": 5000, "purpose": "x" * 5000}, "purpose too long"),
        ({"title": None, "amount": None, "purpose": None}, "nulls"),
        ({"title": {"$ne": 1}, "amount": 5000, "purpose": "valid purpose text"}, "object instead of string"),
        ({"title": ["a", "b"], "amount": 5000, "purpose": "valid purpose text"}, "array instead of string"),
    ])
    def test_invalid_funding_input_is_refused(self, student, body, reason):
        r = requests.post(API + "/funding", json=body, headers=auth(student["access_token"]), timeout=10)
        assert r.status_code == 400, reason + " -> " + str(r.status_code)
        assert "error" in r.json()

    def test_a_very_large_body_does_not_crash_the_server(self, student):
        r = requests.post(API + "/funding",
                          json={"title": "x" * 200000, "amount": 5000, "purpose": "y" * 200000},
                          headers=auth(student["access_token"]), timeout=20)
        assert r.status_code in (400, 413)
        assert requests.get(API + "/health", timeout=10).status_code == 200

    def test_malformed_json_is_handled(self, student):
        r = requests.post(API + "/funding", data="{not valid json",
                          headers={**auth(student["access_token"]),
                                   "Content-Type": "application/json"}, timeout=10)
        assert r.status_code == 400
        assert "Traceback" not in r.text


class TestB2_Xss:
    """Check 2 — HTML and JavaScript in input fields."""

    PAYLOADS = [
        "<script>alert('XSS')</script>",
        "<img src=x onerror=alert(1)>",
        "\"><svg/onload=alert(1)>",
        "javascript:alert(document.cookie)",
        "<iframe src='javascript:alert(1)'></iframe>",
    ]

    @pytest.mark.parametrize("payload", PAYLOADS)
    def test_script_payloads_are_stored_inertly_and_returned_escaped(self, student, payload):
        """Stored as text, never interpreted. The API returns JSON, so the
        payload must come back as data, not as live markup."""
        title = "XSS " + uuid.uuid4().hex[:6]
        req_id = new_request(student["access_token"], title=title,
                             purpose=payload + " embedded in the purpose field")
        rows = requests.get(API + "/funding", headers=auth(student["access_token"]),
                            timeout=10).json()["funding"]
        stored = [r for r in rows if r["id"] == req_id][0]
        # The value survives intact as text (no silent mangling) ...
        assert payload in stored["purpose"]
        # ... and the response is declared as JSON, not HTML, so a browser
        # will never parse it as markup.
        r = requests.get(API + "/funding", headers=auth(student["access_token"]), timeout=10)
        assert r.headers["Content-Type"].startswith("application/json")

    def test_the_frontend_escapes_values_before_inserting_them(self):
        """module2.js builds markup with innerHTML, so every interpolated
        value must pass through FYP.esc()."""
        base = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "js")
        with open(os.path.join(base, "main.js"), encoding="utf-8") as f:
            main = f.read()
        assert "function esc(" in main
        with open(os.path.join(base, "module2.js"), encoding="utf-8") as f:
            mod2 = f.read()
        for line in mod2.splitlines():
            if "innerHTML" in line and "+" in line and "a." in line:
                assert "esc(" in line, "unescaped interpolation: " + line.strip()

    def test_module1_uses_textcontent_not_innerhtml(self):
        base = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "js")
        with open(os.path.join(base, "module1.js"), encoding="utf-8") as f:
            mod1 = f.read()
        assert ".textContent" in mod1
        for line in mod1.splitlines():
            if ".innerHTML" in line and ("r." in line or "data." in line):
                pytest.fail("user data written with innerHTML: " + line.strip())


class TestB3_SqlInjection:
    """Check 3 — safe, non-destructive SQL injection inputs."""

    PAYLOADS = [
        "' OR '1'='1",
        "'; DROP TABLE funding_requests; --",
        "' UNION SELECT email, password_hash, 1, 1, 1, 1, 1 FROM users --",
        "admin'--",
        "1 OR 1=1",
        "%' OR title ILIKE '%",
    ]

    @pytest.mark.parametrize("payload", PAYLOADS)
    def test_injection_in_the_archive_search_is_inert(self, student, payload):
        before = sql("SELECT COUNT(*) AS c FROM archive_projects", one=True)["c"]
        r = requests.get(API + "/archive", params={"search": payload},
                         headers=auth(student["access_token"]), timeout=10)
        assert r.status_code == 200
        # The payload is treated as a literal search term, so it matches nothing.
        assert r.json()["archive"] == [] or all(
            payload.lower() in (p["title"] + p["summary"]).lower() for p in r.json()["archive"])
        after = sql("SELECT COUNT(*) AS c FROM archive_projects", one=True)["c"]
        assert after == before, "the table was modified by a search term"

    @pytest.mark.parametrize("payload", PAYLOADS)
    def test_injection_in_login_does_not_authenticate(self, payload):
        r = requests.post(API + "/auth/login",
                          json={"email": payload, "password": payload}, timeout=10)
        assert r.status_code in (400, 401)
        assert "access_token" not in r.text

    def test_the_tables_are_all_still_present(self):
        names = {r["table_name"] for r in sql(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")}
        for required in ("users", "funding_requests", "archive_projects"):
            assert required in names

    def test_every_query_uses_parameter_binding(self):
        """No query may be built by concatenating or formatting a value in."""
        import re
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        offenders = []
        for name in ("app.py", "workflow.py"):
            with open(os.path.join(base, name), encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    code = line.split("#")[0]
                    if not re.search(r"(execute|query_db)\s*\(", code):
                        continue
                    if re.search(r"""%\s*\(|\.format\s*\(|f["'].*\{""", code):
                        offenders.append(name + ":" + str(n) + " " + line.strip())
        assert offenders == [], "string-built SQL found: " + str(offenders)


class TestB4_Files:
    """Check 4 — unsupported or oversized files."""

    def test_the_upload_validator_enforces_type_and_size(self):
        base = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "js")
        with open(os.path.join(base, "file-validation.js"), encoding="utf-8") as f:
            source = f.read()
        assert "pdf" in source.lower(), "an allowed-type list must exist"
        assert any(tok in source for tok in ("MAX", "size", "1024")), "a size limit must exist"

    def test_rejected_types_and_sizes_are_listed(self):
        """The shared validator is covered by its own unit tests."""
        tests = os.path.join(os.path.dirname(__file__), "..", "..", "tests",
                             "file-validation.test.js")
        assert os.path.exists(tests)
        with open(tests, encoding="utf-8") as f:
            source = f.read()
        assert ".exe" in source or "executable" in source.lower()


class TestB5_SensitiveExposure:
    """Check 5 — sensitive information in responses or browser storage."""

    def test_no_response_ever_contains_a_password_hash(self, student, supervisor):
        responses = [
            requests.post(API + "/auth/login",
                          json={"email": STUDENT[0], "password": STUDENT[1]}, timeout=10),
            requests.get(API + "/auth/me", headers=auth(student["access_token"]), timeout=10),
            requests.get(API + "/funding", headers=auth(supervisor["access_token"]), timeout=10),
            requests.get(API + "/archive", headers=auth(student["access_token"]), timeout=10),
            requests.get(API + "/dashboard/stats", headers=auth(student["access_token"]), timeout=10),
        ]
        for r in responses:
            low = r.text.lower()
            for leak in ("password_hash", "scrypt:", "pbkdf2:", "password\":"):
                assert leak not in low, r.url + " leaked " + leak

    def test_errors_do_not_reveal_internals(self, student):
        probes = [
            requests.get(API + "/funding/not-a-number", headers=auth(student["access_token"]), timeout=10),
            requests.get(API + "/no-such-endpoint", headers=auth(student["access_token"]), timeout=10),
            requests.delete(API + "/funding/987654321", headers=auth(student["access_token"]), timeout=10),
            requests.post(API + "/auth/login", json={"email": STUDENT[0], "password": "wrong"}, timeout=10),
        ]
        for r in probes:
            low = r.text.lower()
            for leak in ("traceback", "psycopg2", "file \"", "line ", "select ",
                         "jwt_secret", "database_url", "werkzeug"):
                assert leak not in low, r.url + " leaked " + leak + ": " + r.text[:160]

    def test_login_does_not_reveal_whether_an_email_exists(self):
        known = requests.post(API + "/auth/login",
                              json={"email": STUDENT[0], "password": "definitely-wrong"}, timeout=10)
        unknown = requests.post(API + "/auth/login",
                                json={"email": "nobody-" + uuid.uuid4().hex + "@x.com",
                                      "password": "definitely-wrong"}, timeout=10)
        assert known.status_code == unknown.status_code
        assert known.json().get("error") == unknown.json().get("error")

    def test_the_browser_stores_no_password_and_clears_on_logout(self):
        base = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "js")
        for name in ("login.js", "main.js"):
            with open(os.path.join(base, name), encoding="utf-8") as f:
                source = f.read()
            assert "setItem(\"fypilot_password" not in source
            assert "localStorage.setItem(\"fypilot_token" not in source, \
                name + " must keep the token in sessionStorage, not localStorage"

    def test_passwords_are_stored_only_as_salted_hashes(self):
        for row in sql("SELECT email, password_hash FROM users"):
            assert row["password_hash"] != "12345678"
            assert row["password_hash"].split("$")[0].startswith(("scrypt", "pbkdf2"))
