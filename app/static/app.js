"use strict";

// ShiftMate dashboard: talks to the REST API in app/server.py.
const $ = (selector) => document.querySelector(selector);

function showMessage(text, isError = false) {
  const el = $("#message");
  el.textContent = text;
  el.className = isError ? "error" : "";
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

async function refresh() {
  const [stats, shiftsData, sleepData] = await Promise.all([
    api("/api/stats"),
    api("/api/shifts"),
    api("/api/sleep"),
  ]);

  const next = stats.next_shift;
  $("#stat-next").textContent = next
    ? `${next.shift_type} · ${next.date} ${next.start_time ?? ""}`
    : "None scheduled";
  $("#stat-nights").textContent = stats.night_shifts_this_month;
  const sleep = stats.sleep_last_7_days;
  $("#stat-sleep").textContent = sleep.entries ? `${sleep.average_hours} h` : "No logs yet";
  $("#stat-debt").textContent = `${sleep.sleep_debt_hours} h`;
  const c = stats.counts_by_type;
  $("#stat-counts").textContent =
    `Morning ${c.morning} · Evening ${c.evening} · Night ${c.night} · Off ${c.off}`;

  $("#shifts-body").innerHTML = shiftsData.shifts.map((s) => `
    <tr>
      <td>${esc(s.date)}</td>
      <td><span class="badge ${esc(s.shift_type)}">${esc(s.shift_type)}</span></td>
      <td>${s.start_time ? `${esc(s.start_time)}–${esc(s.end_time)}` : "—"}</td>
      <td>${esc(s.notes)}</td>
      <td><button class="delete" data-delete-shift="${s.id}" title="Delete">✕</button></td>
    </tr>`).join("") || `<tr><td colspan="5">No shifts yet — add one or generate a rotation.</td></tr>`;

  $("#sleep-body").innerHTML = sleepData.sleep_logs.map((log) => `
    <tr>
      <td>${esc(log.start_datetime.replace("T", " "))}</td>
      <td>${esc(log.end_datetime.replace("T", " "))}</td>
      <td>${log.duration_hours} h</td>
      <td>${esc(log.notes)}</td>
      <td><button class="delete" data-delete-sleep="${log.id}" title="Delete">✕</button></td>
    </tr>`).join("") || `<tr><td colspan="5">No sleep logged yet.</td></tr>`;
}

function formPayload(form) {
  return Object.fromEntries(new FormData(form).entries());
}

$("#shift-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = formPayload(event.target);
  if (!payload.start_time) delete payload.start_time;
  if (!payload.end_time) delete payload.end_time;
  try {
    await api("/api/shifts", { method: "POST", body: JSON.stringify(payload) });
    showMessage("Shift added.");
    await refresh();
  } catch (err) { showMessage(err.message, true); }
});

$("#rotation-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = formPayload(event.target);
  payload.weeks = Number(payload.weeks);
  payload.replace_existing = event.target.replace_existing.checked;
  try {
    const result = await api("/api/rotation/generate", {
      method: "POST", body: JSON.stringify(payload),
    });
    showMessage(`Generated ${result.created} shifts.`);
    await refresh();
  } catch (err) { showMessage(err.message, true); }
});

$("#sleep-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/api/sleep", {
      method: "POST", body: JSON.stringify(formPayload(event.target)),
    });
    showMessage("Sleep logged.");
    await refresh();
  } catch (err) { showMessage(err.message, true); }
});

document.addEventListener("click", async (event) => {
  const shiftId = event.target.dataset.deleteShift;
  const sleepId = event.target.dataset.deleteSleep;
  try {
    if (shiftId) await api(`/api/shifts/${shiftId}`, { method: "DELETE" });
    if (sleepId) await api(`/api/sleep/${sleepId}`, { method: "DELETE" });
    if (shiftId || sleepId) { showMessage("Deleted."); await refresh(); }
  } catch (err) { showMessage(err.message, true); }
});

// Sensible defaults: today for date fields.
const today = new Date().toISOString().slice(0, 10);
document.querySelectorAll('input[type="date"]').forEach((el) => { el.value = today; });

refresh().catch((err) => showMessage(err.message, true));
