/* ==========================================================================
   FYPilot - module1.js (Activity 3 + Activity 6)
   Submit Proposal & Funding Request - validation, backend API storage,
   live list rendering + feedback.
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

  function isEditLabel() {
    return editingId === null ? "Submission failed" : "Update failed";
  }

  function pkr(n) {
    return Number(n).toLocaleString("en-PK");
  }

  /* Activity 8 - id of the request currently being edited (null = creating). */
  let editingId = null;
  /* The submit button's original markup (icon + label), captured once. */
  let PRISTINE_SUBMIT = "Submit request";

  function setErr(id, show, msg) {
    const el = $(id);
    if (!el) return;
    el.classList.toggle("show", show);
    el.textContent = msg;
  }

  function render(requests) {
    const list = $("#reqList");
    const count = $("#m1Count");
    const empty = $("#reqEmpty");
    if (!list) return;

    list.innerHTML = "";
    requests.forEach(function (r) {
      const item = document.createElement("div");
      item.className = "req-item";

      const head = document.createElement("div");
      head.className = "rq-head";
      const b = document.createElement("b");
      b.textContent = r.title;
      const badge = document.createElement("span");
      badge.className = "badge badge-" + (r.status === "Approved" ? "success" : r.status === "Rejected" ? "neutral" : "warning");
      badge.textContent = r.status;
      head.appendChild(b);
      head.appendChild(badge);

      const amt = document.createElement("div");
      amt.className = "rq-amt";
      amt.textContent = "PKR " + pkr(r.amount);

      const p = document.createElement("p");
      p.textContent = r.purpose;

      item.appendChild(head);
      item.appendChild(amt);
      item.appendChild(p);

      /* Activity 8 - a pending request can still be edited or withdrawn by
         its owner. A decided request is read-only, matching the backend. */
      if (r.status === "Pending") {
        const actions = document.createElement("div");
        actions.className = "rq-actions";

        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "btn btn-ghost btn-sm";
        edit.textContent = "Edit";
        edit.setAttribute("aria-label", "Edit request: " + r.title);
        edit.addEventListener("click", function () { startEdit(r); });

        const drop = document.createElement("button");
        drop.type = "button";
        drop.className = "btn btn-ghost btn-sm danger";
        drop.textContent = "Withdraw";
        drop.setAttribute("aria-label", "Withdraw request: " + r.title);
        drop.addEventListener("click", function () { withdraw(r); });

        actions.appendChild(edit);
        actions.appendChild(drop);
        item.appendChild(actions);
      }

      if (editingId === r.id) item.classList.add("is-editing");
      list.appendChild(item);
    });
    if (count) count.textContent = requests.length + (requests.length === 1 ? " item" : " items");
    if (empty) empty.hidden = requests.length > 0;
    if (list.parentElement) list.hidden = requests.length === 0;
  }

  /* ---- Load funding requests from backend -------------------------------- */
  async function loadFunding() {
    try {
      const res = await window.FYP.apiFetch("/funding");
      if (res.ok) {
        const data = await res.json();
        render(data.funding || []);
      }
    } catch (err) {
      console.warn("Funding load failed:", err);
    }
  }

  /* ---- Activity 8: edit an existing pending request ---------------------- */
  function startEdit(r) {
    editingId = r.id;
    $("#m1Title").value = r.title;
    $("#m1Amount").value = r.amount;
    $("#m1Purpose").value = r.purpose;
    const btn = $("#m1Submit");
    if (btn) btn.innerHTML = "Save changes";
    const cancel = $("#m1Cancel");
    if (cancel) cancel.hidden = false;
    const heading = $("#m1FormTitle");
    if (heading) heading.textContent = "Edit funding request";
    ["#m1TitleErr", "#m1AmtErr", "#m1PurposeErr"].forEach(function (id) { setErr(id, false, ""); });
    $("#m1Title").focus();
    loadFunding();
  }

  function cancelEdit() {
    editingId = null;
    const form = $("#moduleForm");
    if (form) form.reset();
    const btn = $("#m1Submit");
    if (btn) btn.innerHTML = PRISTINE_SUBMIT;
    const cancel = $("#m1Cancel");
    if (cancel) cancel.hidden = true;
    const heading = $("#m1FormTitle");
    if (heading) heading.textContent = "Submit a funding request";
    ["#m1TitleErr", "#m1AmtErr", "#m1PurposeErr"].forEach(function (id) { setErr(id, false, ""); });
    loadFunding();
  }

  async function withdraw(r) {
    if (!window.confirm('Withdraw "' + r.title + '"? This cannot be undone.')) return;
    try {
      const res = await window.FYP.apiFetch("/funding/" + r.id, { method: "DELETE" });
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) throw new Error(data.error || "Could not withdraw the request");
      if (editingId === r.id) cancelEdit();
      window.FYP.toast("success", "Request withdrawn", r.title + " was removed.");
      loadFunding();
    } catch (err) {
      window.FYP.toast("error", "Withdraw failed", err.message);
    }
  }

  /* ---- Account menu + logout ------------------------------------------------ */
  function initAccount() {
    const avatar = $("#userAvatar");
    const menuName = $("#umName");
    const menuRoll = $("#umRoll");
    if (avatar) avatar.textContent = session.name.split(" ").filter(Boolean).slice(0, 2).map(function (w) { return w[0].toUpperCase(); }).join("");
    if (menuName) menuName.textContent = session.name;
    if (menuRoll) menuRoll.textContent = session.roll + " · " + (session.role || "Student");
    const um = $("#userMenu");
    if (um) {
      Array.prototype.forEach.call(um.querySelectorAll(".danger-item"), function (item) {
        item.addEventListener("click", function (e) {
          e.preventDefault();
          window.FYP.logout();
        });
      });
    }
  }

  /* ---- Primary task: submit with validation -------------------------------- */
  function initForm() {
    const form = $("#moduleForm");
    if (!form) return;
    PRISTINE_SUBMIT = $("#m1Submit") ? $("#m1Submit").innerHTML : "Submit request";

    form.addEventListener("submit", async function (e) {
      e.preventDefault();

      const title = $("#m1Title").value.trim();
      const amount = $("#m1Amount").value.trim();
      const purpose = $("#m1Purpose").value.trim();
      $("#m1Title").value = title;
      $("#m1Purpose").value = purpose;

      const okTitle = title.length >= 3 && title.length <= 80;
      const okAmount = /^\d{4,7}$/.test(amount);
      const okPurpose = purpose.length >= 5 && purpose.length <= 300;

      setErr("#m1TitleErr", !okTitle, "Proposal title is required (3–80 characters).");
      setErr("#m1AmtErr", !okAmount, "Enter a valid amount in PKR (4–7 digits, e.g. 25000).");
      setErr("#m1PurposeErr", !okPurpose, "Describe the purpose (5–300 characters).");

      $("#m1Title").setAttribute("aria-invalid", okTitle ? "false" : "true");
      $("#m1Amount").setAttribute("aria-invalid", okAmount ? "false" : "true");
      $("#m1Purpose").setAttribute("aria-invalid", okPurpose ? "false" : "true");

      if (!(okTitle && okAmount && okPurpose)) return;

      /* Activity 6 - Send to backend instead of local array */
      const btn = $("#m1Submit");
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner" aria-hidden="true"></span> Submitting…';

      try {
        /* Activity 8 - the same form creates a new request or saves an edit. */
        const isEdit = editingId !== null;
        const res = await window.FYP.apiFetch(
          isEdit ? "/funding/" + editingId : "/funding", {
            method: isEdit ? "PUT" : "POST",
            body: JSON.stringify({
              title: title,
              amount: parseInt(amount, 10),
              purpose: purpose,
            }),
          });
        const data = await res.json().catch(function () { return {}; });

        if (!res.ok) {
          throw new Error(data.error || "Failed to save the request");
        }

        if (isEdit) {
          window.FYP.toast("success", "Request updated",
            "Your changes to this pending request were saved.");
          cancelEdit();
        } else {
          window.FYP.toast("success", "Request submitted",
            "PKR " + pkr(amount) + " added to My Requests (status: Pending).");
          form.reset();
          loadFunding();
        }
      } catch (err) {
        window.FYP.toast("error", isEditLabel(), err.message);
      } finally {
        btn.disabled = false;
        /* Restore the label that matches the CURRENT mode. Restoring the
           label captured before the request would leave "Save changes" on
           screen after an edit had finished. */
        btn.innerHTML = editingId === null ? PRISTINE_SUBMIT : "Save changes";
      }
    });

    const cancelBtn = $("#m1Cancel");
    if (cancelBtn) cancelBtn.addEventListener("click", function (e) {
      e.preventDefault();
      cancelEdit();
    });

    ["#m1Title", "#m1Amount", "#m1Purpose"].forEach(function (sel) {
      const el = $(sel);
      if (!el) return;
      el.addEventListener("input", function () {
        el.removeAttribute("aria-invalid");
        const errMap = { "#m1Title": "#m1TitleErr", "#m1Amount": "#m1AmtErr", "#m1Purpose": "#m1PurposeErr" };
        setErr(errMap[sel], false, "");
      });
    });
  }

  initAccount();
  initForm();
  loadFunding();
})();
