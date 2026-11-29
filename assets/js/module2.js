/* ==========================================================================
   FYPilot - module2.js (Activity 3 + Activity 6)
   FYP Archive Browser - backend API, live search + category filter,
   details view + feedback.
   ========================================================================== */
(function () {
  "use strict";

  const $ = (sel, ctx) => (ctx || document).querySelector(sel);

  if (!window.FYP) {
    if (document.body) document.body.classList.add("core-failed");
    return;
  }

  const session = window.FYP.requireRole();
  if (!session) return;

  const CAT = { ai: "AI & ML", web: "Web & Mobile", cs: "Cyber Security", iot: "IoT & Embedded", ds: "Data Science" };
  /* Integration fix: the backend stores low / medium / high, while this map
     previously used "mid", so a medium entry fell through to the raw value.
     Both spellings are accepted now. */
  const SIM = { low: "Low sim", mid: "Mid sim", medium: "Mid sim", high: "High sim" };
  const SIM_CLS = { low: "sim-low", mid: "sim-mid", medium: "sim-mid", high: "sim-high" };

  let archiveData = [];
  /* Activity 8 - who may change the archive, decided by the server's role.
     The backend enforces this as well; hiding the controls is only a
     convenience, never the security boundary. */
  const EDIT_ROLES = ["supervisor", "coordinator", "library"];
  const DELETE_ROLES = ["coordinator", "library"];
  const myRole = (session.role || "student").toLowerCase();
  const canEdit = EDIT_ROLES.indexOf(myRole) !== -1;
  const canDelete = DELETE_ROLES.indexOf(myRole) !== -1;
  let editingId = null;   // null while adding a new entry
  let current = null;     // entry shown in the details modal

  /* SEC-02 helpers - a value outside the known set is escaped, never
     inserted raw, and an unknown similarity falls back to a safe class. */
  function catLabel(a) {
    return CAT[a.category] ? window.FYP.esc(CAT[a.category]) : window.FYP.esc(String(a.category || ""));
  }
  function simLabel(a) {
    return SIM[a.similarity] ? window.FYP.esc(SIM[a.similarity]) : window.FYP.esc(String(a.similarity || ""));
  }
  function simClass(a) {
    return SIM_CLS[a.similarity] || "sim-low";
  }

  function render() {
    const list = $("#m2List");
    const total = $("#m2Total");
    const empty = $("#m2Empty");
    if (!list) return;

    /* Activity 8 - the search and filter are applied by the database now,
       so whatever the server returned is already the result set. */
    const matches = archiveData;

    list.innerHTML = "";
    matches.forEach(function (a) {
      const el = document.createElement("div");
      el.className = "arc-card";
      el.setAttribute("data-id", a.id);
      el.setAttribute("tabindex", "0");
      el.setAttribute("role", "button");
      el.setAttribute("aria-label", "View details of " + a.title);
      /* SEC-02: every interpolated value is escaped, and the category and
         similarity labels fall back to an escaped value rather than raw
         text, so a stored payload can never become markup. */
      el.innerHTML =
        '<span class="ac-ico" aria-hidden="true">' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg></span>' +
        '<span class="ac-info"><b>' + window.FYP.esc(a.title) + "</b>" +
        "<span>" + window.FYP.esc(String(a.year)) + " · " + catLabel(a) + " · " + window.FYP.esc(a.supervisor) + "</span></span>" +
        '<span class="sim-chip ' + simClass(a) + '">' + simLabel(a) + "</span>" +
        '<svg class="chev" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>';

      el.addEventListener("click", function () { openDetails(a); });
      el.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openDetails(a); } });
      list.appendChild(el);
    });

    if (total) total.textContent = matches.length + (matches.length === 1 ? " project" : " projects") + " shown";
    if (empty) empty.hidden = matches.length > 0;
  }

  function openDetails(a) {
    current = a;
    const actions = $("#m2ModalActions");
    if (actions) actions.hidden = !canEdit;
    const del = $("#m2DeleteBtn");
    if (del) del.hidden = !canDelete;
    const t = $("#m2ModalTitle");
    const meta = $("#m2ModalMeta");
    const body = $("#m2ModalBody");
    const tags = $("#m2ModalTags");
    if (t) t.textContent = a.title;
    if (meta) meta.textContent = a.year + " · " + (CAT[a.category] || a.category) + " · Supervisor: " + a.supervisor;
    if (body) body.textContent = a.summary;
    if (tags) tags.innerHTML = '<span class="sim-chip ' + simClass(a) + '">' + simLabel(a) + "</span>";
    window.FYP.openModal($("#m2Modal"));
  }

  /* ---- Load archive from backend ------------------------------------------ */
  /* ---- Load archive from backend (search + filter done by the database) -- */
  async function loadArchive() {
    const searchEl = $("#m2Search");
    const filterEl = $("#m2Filter");
    const params = new URLSearchParams();
    if (searchEl && searchEl.value.trim()) params.set("search", searchEl.value.trim());
    if (filterEl && filterEl.value && filterEl.value !== "all") params.set("category", filterEl.value);
    const qs = params.toString();
    try {
      const res = await window.FYP.apiFetch("/archive" + (qs ? "?" + qs : ""));
      if (res.ok) {
        const data = await res.json();
        archiveData = data.archive || [];
        render();
      } else {
        window.FYP.toast("error", "Could not load the archive", "Please try again.");
      }
    } catch (err) {
      console.warn("Archive load failed:", err);
      window.FYP.toast("error", "Could not load the archive", "Check your connection.");
    }
  }

  /* ---- Activity 8: add, edit and delete archive entries ------------------ */
  function showForm(entry) {
    editingId = entry ? entry.id : null;
    const form = $("#m2Form");
    if (!form) return;
    $("#m2FormTitle").textContent = entry ? "Edit archive entry" : "Add archive entry";
    $("#m2fTitle").value = entry ? entry.title : "";
    $("#m2fYear").value = entry ? entry.year : new Date().getFullYear();
    $("#m2fCategory").value = entry ? entry.category : "ai";
    $("#m2fSimilarity").value = entry ? entry.similarity : "low";
    $("#m2fSupervisor").value = entry ? entry.supervisor : "";
    $("#m2fSummary").value = entry ? entry.summary : "";
    $("#m2fErr").textContent = "";
    $("#m2fErr").classList.remove("show");
    form.hidden = false;
    $("#m2fTitle").focus();
  }

  function hideForm() {
    editingId = null;
    const form = $("#m2Form");
    if (form) form.hidden = true;
  }

  function formError(msg) {
    const el = $("#m2fErr");
    if (!el) return;
    el.textContent = msg;
    el.classList.toggle("show", Boolean(msg));
  }

  async function saveEntry(e) {
    e.preventDefault();
    const title = $("#m2fTitle").value.trim();
    const supervisor = $("#m2fSupervisor").value.trim();
    const summary = $("#m2fSummary").value.trim();
    const year = parseInt($("#m2fYear").value, 10);

    /* Client-side checks mirror the server's rules so the user gets quick
       feedback; the server validates again regardless. */
    if (title.length < 3 || title.length > 200) return formError("Title must be 3-200 characters.");
    if (!Number.isInteger(year) || year < 2000 || year > 2100) return formError("Year must be between 2000 and 2100.");
    if (supervisor.length < 2) return formError("Supervisor name is required.");
    if (summary.length < 3) return formError("Summary is required.");
    formError("");

    const payload = {
      title: title, year: year,
      category: $("#m2fCategory").value,
      supervisor: supervisor,
      similarity: $("#m2fSimilarity").value,
      summary: summary,
    };
    const btn = $("#m2fSave");
    btn.disabled = true;
    try {
      const res = await window.FYP.apiFetch(
        editingId ? "/archive/" + editingId : "/archive",
        { method: editingId ? "PUT" : "POST", body: JSON.stringify(payload) });
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) throw new Error(data.error || "Could not save the entry");
      window.FYP.toast("success", editingId ? "Entry updated" : "Entry added", title);
      hideForm();
      loadArchive();
    } catch (err) {
      formError(err.message);
    } finally {
      btn.disabled = false;
    }
  }

  async function deleteEntry() {
    if (!current) return;
    if (!window.confirm('Delete "' + current.title + '" from the archive? This cannot be undone.')) return;
    try {
      const res = await window.FYP.apiFetch("/archive/" + current.id, { method: "DELETE" });
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) throw new Error(data.error || "Could not delete the entry");
      window.FYP.toast("success", "Entry deleted", current.title);
      window.FYP.closeModal($("#m2Modal"));
      hideForm();
      loadArchive();
    } catch (err) {
      window.FYP.toast("error", "Delete failed", err.message);
    }
  }

  function initManage() {
    const bar = $("#m2Manage");
    if (bar) bar.hidden = !canEdit;
    const hint = $("#m2RoleHint");
    if (hint && canEdit) {
      hint.textContent = canDelete
        ? "Signed in as " + myRole + " - you may add, edit and delete entries."
        : "Signed in as " + myRole + " - you may add and edit entries, but not delete them.";
    }
    const add = $("#m2AddBtn");
    if (add) add.addEventListener("click", function () { showForm(null); });
    const cancel = $("#m2fCancel");
    if (cancel) cancel.addEventListener("click", hideForm);
    const form = $("#m2Form");
    if (form) form.addEventListener("submit", saveEntry);
    const edit = $("#m2EditBtn");
    if (edit) edit.addEventListener("click", function () {
      window.FYP.closeModal($("#m2Modal"));
      showForm(current);
    });
    const del = $("#m2DeleteBtn");
    if (del) del.addEventListener("click", deleteEntry);
  }

  function initAccount() {
    const avatar = $("#userAvatar");
    const um = $("#userMenu");
    if (avatar) avatar.textContent = session.name.split(" ").filter(Boolean).slice(0, 2).map(function (w) { return w[0].toUpperCase(); }).join("");
    if (um) {
      Array.prototype.forEach.call(um.querySelectorAll(".danger-item"), function (item) {
        item.addEventListener("click", function (e) { e.preventDefault(); window.FYP.logout(); });
      });
    }
  }

  function initBrowser() {
    const search = $("#m2Search");
    const filter = $("#m2Filter");
    if (!search || !filter) return;
    /* Searching now re-queries the database rather than filtering in memory. */
    search.addEventListener("input", window.FYP.debounce(loadArchive, 220));
    filter.addEventListener("change", loadArchive);
  }

  initAccount();
  initBrowser();
  initManage();
  loadArchive();
})();
