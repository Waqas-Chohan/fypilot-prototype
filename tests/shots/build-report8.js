/* Final Activity 8 — build ACTIVITY_8_REPORT.docx from the captured evidence.
   Run after tests/shots/capture8.py:  node tests/shots/build-report8.js       */
const fs = require("fs"), path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, ImageRun, AlignmentType, LevelFormat, PageBreak,
} = require("/opt/npm-tools/node_modules/docx");

const ROOT = path.join(__dirname, "..", "..");
const DIR = path.join(ROOT, "screenshots", "activity8");
const OUT = path.join(ROOT, "ACTIVITY_8_REPORT.docx");

let figure = 0;

function png(file, maxW = 600) {
  const buf = fs.readFileSync(path.join(DIR, file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const maxH = 740;
  let k = maxW / w;
  if (h * k > maxH) k = maxH / h;
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 100, after: 60 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: buf,
      transformation: { width: Math.round(w * k), height: Math.round(h * k) } })],
  });
}

const cap = (t) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { after: 220 },
  children: [new TextRun({ text: t, italics: true, size: 19, color: "555555" })],
});
const shot = (file, caption, w) => { figure += 1; return [png(file, w), cap(`Figure ${figure} — ${caption}`)]; };

const h1 = (t) => new Paragraph({ text: t, heading: HeadingLevel.HEADING_1, spacing: { before: 260, after: 120 } });
const h2 = (t) => new Paragraph({ text: t, heading: HeadingLevel.HEADING_2, spacing: { before: 200, after: 100 } });
const h3 = (t) => new Paragraph({ text: t, heading: HeadingLevel.HEADING_3, spacing: { before: 160, after: 80 } });
const p = (t, o = {}) => new Paragraph({ spacing: { after: 140 }, children: [new TextRun({ text: t, ...o })] });
const b = (t) => new Paragraph({ text: t, numbering: { reference: "bl", level: 0 }, spacing: { after: 60 } });
const code = (t) => new Paragraph({
  spacing: { after: 50 }, shading: { type: ShadingType.CLEAR, fill: "F1F5F9" },
  children: [new TextRun({ text: t, font: "Consolas", size: 18 })],
});
const brk = () => new Paragraph({ children: [new PageBreak()] });

function tbl(head, rows, widths) {
  const total = widths.reduce((a, c) => a + c, 0);
  const mk = (t, w, hd) => new TableCell({
    width: { size: w, type: WidthType.DXA },
    margins: { top: 70, bottom: 70, left: 100, right: 100 },
    shading: hd ? { type: ShadingType.CLEAR, fill: "0B1530" } : undefined,
    children: String(t).split("\n").map((line, i) => new Paragraph({
      spacing: { after: i === String(t).split("\n").length - 1 ? 0 : 40 },
      children: [new TextRun({ text: line, bold: hd, color: hd ? "FFFFFF" : "000000", size: 18 })],
    })),
  });
  const table = new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: head.map((t, i) => mk(t, widths[i], true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((t, i) => mk(t, widths[i], false)) })),
    ],
  });
  return table;
}

const kids = [
  new Paragraph({ text: "FYPilot — Final Activity 8", heading: HeadingLevel.TITLE }),
  p("Final Project Completion, Security Testing and Validation", { bold: true, size: 26 }),
  p("Secure Software Development · FAST NUCES Chiniot-Faisalabad"),
  p("Project: FYPilot — Intelligent Final Year Project Lifecycle Management Platform"),
  p("Group member: M. Waqas (23F-3041) — single-member group, as recorded in Activity 3"),
  p("Repository: https://github.com/Waqas-Chohan/fypilot-prototype"),
  p("Stack: HTML, CSS and vanilla JavaScript frontend · Python Flask backend · PostgreSQL 16 · JWT with server-side sessions · Werkzeug scrypt password hashing"),

  h1("1. Summary"),
  p("This activity finished the two modules that were started in Activity 3, integrated them fully with the Flask and PostgreSQL backend, and then tested the complete application against the security concepts covered during the course."),
  p("Two real security weaknesses were found during testing and both were corrected and re-verified. Every other control that was tested already worked, and those passing tests are recorded as evidence rather than being written up as faults."),
  tbl(["Outcome", "Detail"], [
    ["Module work completed", "Module 1 gained edit and withdraw for its owner; Module 2 gained add, edit, delete and database-driven search. Four new REST endpoints were written."],
    ["Security weaknesses found", "2 — both confirmed by demonstration, corrected, and re-tested (SEC-01 and SEC-02)."],
    ["Security checks performed", "10, as required by the brief (5 authentication and authorization, 5 input and application security)."],
    ["Automated tests", "65 new security tests, plus 57 workflow tests, the Activity 6 API script and 4 frontend suites — all passing."],
    ["Defects fixed in earlier work", "4 — two test suites that no longer ran, a similarity-label mismatch, and invisible button labels."],
  ], [2400, 6000]),

  h1("2. How to Run and Verify"),
  code("createdb fypilot"),
  code("psql -U postgres -d fypilot -f backend/database_setup.sql"),
  code("cd backend && pip install -r requirements.txt"),
  code("cp .env.example .env        # then fill in JWT_SECRET_KEY and DATABASE_URL"),
  code("ALLOW_FAULT_INJECTION=true python app.py          # backend on :5000"),
  code("python -m http.server 8080  # from the repository root, frontend on :8080"),
  code(""),
  code("cd backend && python -m pytest tests/test_activity8_security.py -v   # 65 security tests"),
  code("cd backend && python -m pytest tests/test_activity7.py -v            # 57 workflow tests"),
  code("cd backend && python tests/test_api.py                               # Activity 6 API script"),
  code("node tests/run-tests.js                                              # frontend suites"),
  code("python tests/shots/capture8.py                                       # regenerate every figure"),
  p("Demo accounts, all with the password 12345678: w.saqib@student.nu.edu.pk and ayesha@student.nu.edu.pk (students), tahir@faculty.nu.edu.pk and sana@faculty.nu.edu.pk (supervisors), coordinator@nu.edu.pk (coordinator)."),
  p("Every figure in this report was produced by tests/shots/capture8.py from a real browser session, a real HTTP call or a real SQL query. Nothing is mocked or hand-drawn.", { italics: true }),

  brk(),
  h1("3. Part A — Individual Module Completion"),

  h2("3.1 Task 1 — Review of the existing implementation"),
  p("Both modules were reviewed against the questions in the brief. The result was a list of nine concrete gaps."),
  tbl(["Review question", "Module 1 — Proposal & Funding", "Module 2 — Archive Browser"], [
    ["Are all intended features implemented?", "No — a student could create and list requests but could not correct a mistake or cancel one.", "No — the browser was read-only; nothing in the interface could add, correct or remove an entry."],
    ["Are frontend forms connected to the backend?", "Yes — create and list already used the API.", "Yes for reading, but the backend's search support was unused."],
    ["Are insertion and retrieval working?", "Yes.", "Yes."],
    ["Are update and delete implemented?", "No. PUT existed but only for a supervisor's approve or reject; there was no DELETE at all.", "No. Neither PUT nor DELETE existed on the server."],
    ["Are roles and permissions enforced?", "Partly — coordinators were not treated as reviewers, and a decided request could be re-decided repeatedly.", "Partly — POST checked the role, but there was no interface and no rule for who may delete."],
    ["Is input validation and error handling present?", "Yes on create; nothing existed for update.", "Yes on create; nothing existed for update."],
    ["Any incomplete features or integration problems?", "The Activity 7 state machine was not reachable from this screen.", "Search and filtering ran in the browser over the whole table, and the similarity label did not match the value the server stores."],
  ], [2300, 3100, 3000]),

  h2("3.2 Task 2 — Development work completed"),
  p("Nine items were implemented. Four new REST endpoints were added, each with ownership and role checks, validation and state rules."),
  tbl(["#", "What was completed", "Where"], [
    ["1", "A student can edit the title, amount and purpose of their own request while it is still Pending.", "PUT /api/funding/<id> (owner branch), module1.js, module1.html"],
    ["2", "A student can withdraw their own Pending request. A decided request is kept, so approval history cannot be erased.", "DELETE /api/funding/<id>, module1.js"],
    ["3", "A decision is final: an already approved or rejected request cannot be decided again.", "PUT /api/funding/<id> (reviewer branch)"],
    ["4", "Coordinators are reviewers alongside supervisors, matching the role model from Activity 2.", "REVIEWER_ROLES in app.py"],
    ["5", "Archive entries can be corrected.", "PUT /api/archive/<id>, module2.js, module2.html"],
    ["6", "Archive entries can be removed, by coordinators and library staff only.", "DELETE /api/archive/<id>, module2.js"],
    ["7", "Archive search and category filtering are now done by the database, not in the browser.", "loadArchive() in module2.js, using the existing query parameters"],
    ["8", "The archive management interface appears only for the roles that may use it.", "initManage() in module2.js"],
    ["9", "The similarity label mismatch between the frontend and the stored value was corrected.", "SIM maps in module2.js"],
  ], [500, 4900, 3000]),

  h2("3.3 Task 3 — Module 1 verified"),
  ...shot("a1-module1-form-filled.png", "Module 1: a valid funding request, ready to submit.", 480),
  ...shot("a2-module1-after-create.png", "The request is saved to PostgreSQL and appears as Pending, with Edit and Withdraw offered to its owner.", 520),
  ...shot("a3-module1-edit-mode.png", "Edit mode: the form is filled from the stored record, the heading and button change, and a Cancel option appears.", 520),
  ...shot("a4-module1-after-edit.png", "After saving, the amount is updated in the database and the form returns to its create state.", 520),
  ...shot("a5-module1-validation.png", "Invalid input is refused with a message on each field. The same rules are applied again by the server.", 480),
  ...shot("a6-module1-after-withdraw.png", "After withdrawing, the request is gone from the list and from the database.", 520),

  h2("3.4 Task 3 — Module 2 verified"),
  ...shot("a7-module2-coordinator-controls.png", "Signed in as the coordinator: the management bar appears and states what this role may do.", 520),
  ...shot("a8-module2-add-form.png", "Adding an archive entry, with the category and similarity restricted to valid choices.", 500),
  ...shot("a9-module2-after-add.png", "The new entry is stored and appears at the top of the list.", 520),
  ...shot("a10-module2-server-search.png", "Searching re-queries the database rather than filtering the page.", 520),
  ...shot("a11-module2-details-with-actions.png", "The details view offers Edit and Delete to a role that may use them.", 450),
  ...shot("a12-module2-after-delete.png", "After deletion the entry is removed from the archive.", 520),
  ...shot("a13-module2-student-no-controls.png", "The same page as a student: no management controls at all. The server refuses these actions regardless.", 520),

  brk(),
  h1("4. Part B — Final Security Testing and Validation"),
  p("Ten checks were carried out against the running application. Each is listed below with what was expected, what actually happened, and the figure that shows it."),

  h2("4.1 Task 1 — Authentication and authorization"),
  ...shot("b1-no-login.png", "Check 1 — every protected route, including the four new ones, refuses an anonymous caller.", 520),
  ...shot("b2-invalid-jwt.png", "Check 2 — garbage, tampered, unsigned and expired tokens are all refused; the genuine token still works.", 520),
  ...shot("b3-wrong-role.png", "Check 3 — role restrictions, including the narrower rule for deletion and the refusal to grant a role at registration.", 520),
  ...shot("b4-another-users-records.png", "Check 4 — another student's record cannot be read, edited or deleted by changing the id.", 520),
  ...shot("b5-logout.png", "Check 5 — logout revokes the session in the database, and the same token replayed afterwards is refused.", 520),

  h2("4.2 Task 2 — Input and application security"),
  ...shot("b6-bad-input.png", "Check 6 — empty, short, over-long, negative, non-numeric and wrong-typed input are all refused, and a 400 KB body does not bring the server down.", 520),
  ...shot("b7-xss.png", "Check 7 — script payloads are stored as inert text and served as JSON; the payload that did cause a problem is covered in section 5.", 520),
  ...shot("b8-sql-injection.png", "Check 8 — injection strings are treated as literal search terms; row counts are unchanged and no table was dropped.", 520),
  ...shot("b9-files.png", "Check 9 — the shared upload validator restricts type and size, and its unit tests cover rejected files.", 520),
  ...shot("b10-sensitive-exposure.png", "Check 10 — no response carries password material, failed logins are indistinguishable, and errors stay generic.", 520),

  h2("4.3 The five required security test cases"),
  p("The brief asks for at least five test cases with expected and actual results. These five are the sharpest of the ten checks; all of them are automated in backend/tests/test_activity8_security.py."),
  tbl(["#", "Test case", "Expected result", "Actual result", "Status"], [
    ["T1", "Call every protected endpoint with no Authorization header.", "HTTP 401 on all of them; no data returned.", "HTTP 401 on all 11 endpoints tested, including the four added in this activity.", "Pass"],
    ["T2", "Change a JWT payload to another user's id and re-sign it with a guessed key; also try alg=none and an expired token.", "All refused; only the genuine token works.", "All three refused (401/422). The genuine token still returned HTTP 200.", "Pass"],
    ["T3", "As student B, edit and delete student A's funding request using its real id, then walk ids 1–29.", "No record belonging to another owner may be changed, and its existence must not be confirmed.", "HTTP 404 in every case, no ids modified, and A's record unchanged in the database.", "Pass"],
    ["T4", "Store <img src=x onerror=alert(1)> in the archive category field as a supervisor, then open the archive as a student.", "The payload should be stored as text and never execute.", "FAILED on first run — the script executed in the student's browser. Corrected as SEC-02, then re-tested and passed.", "Fail, then pass"],
    ["T5", "Log out, then replay the identical token against a protected endpoint.", "HTTP 401; the session must be dead on the server, not only in the browser.", "HTTP 401, and the session row shows revoked_at set.", "Pass"],
  ], [420, 2700, 2300, 2500, 880]),

  brk(),
  h1("5. Task 3 — Security Weaknesses Found and Corrected"),
  p("Two weaknesses were found. Both are documented below in the form the brief asks for: affected component, description, how it was discovered, possible impact, and the corrective action taken."),

  h2("5.1 SEC-01 — Role-restricted controls were displayed to users who may not use them"),
  tbl(["Field", "Detail"], [
    ["Affected component", "Frontend presentation layer — assets/css/styles.css, affecting module2.html (archive management bar and Add button) and module1.html (Cancel edit button)."],
    ["Description", "Elements that must start hidden were marked with the HTML hidden attribute, but the new CSS gave them display:flex. An author display rule outranks the user-agent rule that hidden relies on, so those controls were painted for every visitor, including students."],
    ["How it was discovered", "A Playwright check asserted that a student signing in to Module 2 sees no management controls. It reported the bar as visible."],
    ["Possible security impact", "Low to moderate. The server still refused every action, so no data could be changed — this was not a privilege escalation. The harm is that the interface advertised coordinator-only operations to students, which is poor least-privilege practice and invites probing of endpoints a student should not know about."],
    ["Corrective action", "A single authoritative rule, [hidden] { display: none !important; }, was added to the stylesheet so the attribute cannot be overridden anywhere in the site. The server-side role checks were left exactly as they were: they remain the real boundary."],
  ], [1700, 6700]),
  ...shot("sec01-before-student-sees-manage.png", "SEC-01 before: a student sees the archive management bar (outlined in red).", 520),
  ...shot("a13-module2-student-no-controls.png", "SEC-01 after: the same page, same student, with the controls correctly absent.", 520),

  h2("5.2 SEC-02 — Stored cross-site scripting through the archive category field"),
  tbl(["Field", "Detail"], [
    ["Affected component", "Backend validation in backend/app.py (create and update archive), and the list renderer in assets/js/module2.js."],
    ["Description", "The category field accepted any text up to 50 characters, with no list of permitted values. The archive list builds its markup with innerHTML and, when a category was not one of the five known keys, inserted the raw stored value instead of a label. A privileged user could therefore store HTML that ran in every other user's browser."],
    ["How it was discovered", "A lint-style test asserted that every value interpolated into innerHTML passes through the escaping helper, and flagged the fallback. The finding was then confirmed by storing <img src=x onerror=alert(1)> as a supervisor and loading the archive as a student in a real browser, where the injected element rendered and alert() executed."],
    ["Possible security impact", "High. This is stored XSS reaching every user who opens the archive. Because the frontend keeps the JWT in sessionStorage, script running on the page could read that token and act as the victim — including a coordinator. The attacker needs a supervisor, coordinator or library account, so it is an insider or compromised-account path rather than an anonymous one."],
    ["Corrective action", "Two layers. On the server, a VALID_CATEGORIES allowlist now rejects any category outside ai, web, cs, iot or ds, on both create and update. In the browser, every interpolated value — the category and similarity labels included — is escaped, and unknown values fall back to an escaped string rather than raw text."],
  ], [1700, 6700]),
  ...shot("sec02-before-stored-xss.png", "SEC-02 before: the injected element renders inside a student's archive list, and alert() executed.", 520),
  ...shot("sec02-after-stored-xss.png", "SEC-02 after: the same row, still in the database, now displayed as harmless text.", 520),
  ...shot("sec02-api-after.png", "SEC-02 after: the server rejects the payload outright, and the legacy row is shown to be inert.", 520),
  p("The second figure above is worth noting: the row holding the payload was deliberately left in the database. It no longer executes, which shows that the browser-side escaping works on its own and that the two layers are genuinely independent.", { italics: true }),

  h2("5.3 Task 4 — Final verification"),
  p("After both corrections, every test was run again from a clean start. Nothing regressed, and the two weaknesses no longer reproduce."),
  ...shot("c1-all-test-runs.png", "All four test suites run against the final build.", 520),

  brk(),
  h1("6. Other Defects Found and Fixed"),
  p("Four further problems were found while finishing the work. None is a security weakness, but each was fixed so the submitted project runs cleanly."),
  tbl(["#", "Problem", "Cause", "Fix"], [
    ["D1", "The Activity 5 XSS feedback test failed.", "Activity 6 introduced JWTs and requireRole() began demanding a token, but the test only seeded a profile, so the page redirected to login.", "The test now seeds a token as well. All 20 of its assertions pass."],
    ["D2", "The Activity 6 API script only passed on an empty database.", "It registered a fixed email address and inserted a fixed archive row, so a second run hit a duplicate.", "Both values now carry a per-run suffix, and the script passes repeatedly."],
    ["D3", "A medium-similarity archive entry showed the raw word \"medium\" instead of a label.", "The frontend map used the key \"mid\" while the backend stores \"medium\".", "The map accepts both spellings."],
    ["D4", "The Edit and Cancel buttons had invisible labels.", "They reused .btn-ghost, which is white text intended for dark backgrounds, on a white card.", "The text colour is set explicitly for these buttons."],
  ], [420, 2700, 2900, 2400]),

  h1("7. Database"),
  ...shot("c2-database-schema.png", "The tables and the columns used by both modules.", 520),
  ...shot("c3-stored-records.png", "Stored records after testing: users with hashed passwords, funding requests by status, and archive entries.", 520),
  p("Database files included with this submission:"),
  b("backend/database_setup.sql — one script that creates every table, constraint, index and trigger. It was verified by running it against an empty database."),
  b("backend/database_backup.sql — a pg_dump of the working database, including the data shown in these figures."),
  b("backend/schema.sql and backend/schema_activity7.sql — the two parts the application applies at start-up."),

  h1("8. Part C — Previous Activities"),
  p("All seven earlier activities are included in their updated form. ACTIVITIES_INDEX.md in the repository root lists each one with its documents, its code and what changed for this submission."),
  tbl(["Activity", "Documents", "Updated for this submission"], [
    ["1 — Frontend prototype and navigation", "README.md, SUBMISSION_REPORT.md", "Navigation re-checked; the SEC-01 fix applies site-wide"],
    ["2 — Role-based interfaces", "ACTIVITY_2_REPORT.md, SSD Development Activity 2.pdf", "Coordinators are now reviewers in the backend as well as the UI"],
    ["3 — Individual modules and integration", "ACTIVITY_3_REPORT.md, Development Activity 3 SSD.pdf", "Both modules completed — this activity's Part A"],
    ["4 — Dependency matrix, graph, failure analysis", "ACTIVITY_4_REPORT.md, FYPilot_Activity4_Dependency_Mapping_and_Failure_Analysis.docx", "Still accurate for the deployed components"],
    ["5 — WSES dashboard and rankings", "ACTIVITY_5_REPORT.docx / .md", "Broken XSS test repaired (D1); all frontend suites pass"],
    ["6 — Secure coding and testing", "ACTIVITY_6_REPORT.docx", "API script made re-runnable (D2); category allowlist added (SEC-02)"],
    ["7 — Backend, database, JWT, authorization", "ACTIVITY_7_REPORT.docx", "Unchanged and passing; supplies the logout evidence here"],
  ], [2300, 3600, 2500]),

  h1("9. Individual Contribution"),
  p("As recorded in Activity 3, this group has a single member, so both modules and all integration and testing work were carried out by the same person."),
  tbl(["Member", "Modules owned", "Work completed in Activity 8"], [
    ["M. Waqas (23F-3041)",
     "Module 1 — Submit Proposal & Funding Request\nModule 2 — FYP Archive Browser\nShared backend, database and integration",
     "Reviewed both modules and listed nine gaps (Part A, Task 1).\n" +
     "Implemented owner edit and withdraw for Module 1, including the final-decision rule and coordinator reviewer role.\n" +
     "Implemented add, edit, delete and database-driven search for Module 2, with role-dependent controls.\n" +
     "Wrote the four new REST endpoints with ownership, role, validation and state checks.\n" +
     "Carried out all ten security checks and wrote the 65 automated security tests.\n" +
     "Found, corrected and re-verified SEC-01 and SEC-02, and fixed four further defects.\n" +
     "Produced the database setup script, the evidence capture script and this report."],
  ], [1700, 2800, 3900]),
  p("Because the group has one member, the brief's instruction that both members take part in integration and final testing is met by that member performing both roles: each module was first verified on its own (Part A, Task 3), and the complete integrated application was then tested as a whole (Part B)."),

  h1("10. Conclusion"),
  p("FYPilot is now a complete and integrated full-stack application. Both modules work as part of the whole system rather than as isolated screens: every action goes through the Flask API, is checked against the caller's role and ownership, is validated on the server as well as in the browser, and is stored in PostgreSQL."),
  p("The security testing did its job. Nine of the ten checks confirmed controls that already worked, and the tenth uncovered a genuine stored cross-site scripting vulnerability that would have affected every user of the archive. A second, smaller weakness in how role-restricted controls were displayed was also found and corrected. Both fixes were applied in depth rather than at a single point, and both were re-tested afterwards."),
  p("The clearest lesson from this activity is that the two weaknesses were found by tests that checked a rule rather than a screen — one asserted that a student sees no management controls, the other that every value placed into markup is escaped. Neither would have been caught by using the application normally, because in both cases the page looked correct."),
];

const doc = new Document({
  numbering: { config: [{ reference: "bl", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 220 } } } }] }] },
  styles: {
    default: { document: { run: { font: "Calibri", size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal",
        run: { size: 44, bold: true, color: "0B1530", font: "Calibri" },
        paragraph: { spacing: { after: 120 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal",
        run: { size: 30, bold: true, color: "1C4E63", font: "Arial" } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal",
        run: { size: 25, bold: true, color: "1C4E63", font: "Arial" } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal",
        run: { size: 22, bold: true, color: "1C4E63", font: "Arial" } },
    ],
  },
  sections: [{ properties: { page: { margin: { top: 1000, bottom: 1000, left: 900, right: 900 } } }, children: kids }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log("wrote", OUT, (buf.length / 1024 / 1024).toFixed(2) + " MB,", figure, "figures");
});
