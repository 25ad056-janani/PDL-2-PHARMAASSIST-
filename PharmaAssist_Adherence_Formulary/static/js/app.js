const API = "/api/adherence-formulary", $ = id => document.getElementById(id), charts = {};
const esc = v => String(v ?? "–").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const table = (head, rows) => `<table class="table table-sm"><tr>${head.map(h => `<th>${h}</th>`).join("")}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</table>`;
async function call(path, data) {
  const r = await fetch(API + path, data && {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)});
  const j = await r.json();
  if (!r.ok) { say(j.error); throw new Error(j.error); }
  return j;
}
function say(t) { $("msg").textContent = t; $("msg").classList.remove("d-none"); }
function chart(id, type, labels, datasets) {
  if (!window.Chart) return;
  charts[id]?.destroy();
  charts[id] = new Chart($(id), {type, data: {labels, datasets}});
}
async function load() {
  const d = await call("/dashboard"), o = d.overall;
  const attention = d.patients.filter(p => ["High", "Medium"].includes(p.risk.level));
  $("cards").innerHTML = [["Adherence %", o.adherence], ["Taken on time", o.taken], ["Missed", o.missed], ["Delayed", o.delayed],
    ["Need attention", attention.length], ["Low stock", d.refills.filter(r => r.low).length]]
    .map(([k, v]) => `<div class="col-6 col-md-2"><div class="card card-body text-center"><small>${k}</small><h4>${esc(v)}</h4></div></div>`).join("");
  chart("pie", "doughnut", ["Taken", "Delayed", "Missed"], [{data: [o.taken, o.delayed, o.missed]}]);
  chart("bar", "bar", d.formulary.map(f => f.category), [{label: "Average sample cost", data: d.formulary.map(f => f.avg_cost)}]);
  $("patients").innerHTML = table(["Patient", "Adherence %", "Risk", "Why"], d.patients.map(p => [esc(p.name), esc(p.adherence), p.risk.level, esc(p.risk.reasons.join("; "))]));
  const chosen = $("patient").value;
  $("patient").innerHTML = d.patients.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  if (chosen) $("patient").value = chosen;
  $("refills").innerHTML = table(["Refill by", "Patient", "Medicine", "Days left", "Runs out"], d.refills.map(r => [r.refill_by, esc(r.patient), esc(r.medicine), r.days_left + (r.low ? " ⚠️" : ""), r.runout]));
  $("freport").innerHTML = table(["Category", "Total", "Covered", "Available", "Needs PA", "Avg cost"], d.formulary.map(f => [f.category, f.total, f.covered, f.available, f.needs_pa, f.avg_cost]));
  const m = await call("/reminders");
  $("reminders").innerHTML = m.current.map(r => `<li class="list-group-item">${esc(r.message)} ${r.dose_id ? `<button class="btn btn-sm btn-success" onclick="take(${r.dose_id})">Mark taken</button>` : ""}</li>`).join("") || "<li class='list-group-item'>None</li>";
  $("rhistory").innerHTML = m.history.map(r => `<div>${esc(r.message)}</div>`).join("");
  await Promise.all([patientReport(), meds(), auth()]);
}
async function patientReport() {
  if (!$("patient").value) return;
  const r = await call(`/patients/${$("patient").value}/report?period=${$("period").value}`);
  chart("trend", "line", r.summary.map(s => s.period), [{label: "Adherence %", data: r.summary.map(s => s.adherence)}]);
  $("risk").textContent = `Adherence ${r.stats.adherence ?? "n/a"}% · Risk ${r.risk.level}: ${r.risk.reasons.join("; ")}`;
  $("history").innerHTML = table(["Due", "Medicine", "Status", "Taken at"], r.history.map(h => [h.due_at.slice(0, 16), esc(h.medicine), h.status, esc(h.taken_at?.slice(0, 16))]));
}
async function take(id) { await call(`/doses/${id}/taken`, {}); load(); }
async function meds() {
  const list = await call("/medicines?q=" + encodeURIComponent($("q").value));
  $("meds").innerHTML = table(["", "Name", "Category", "Cost", "Covered", "Tier", "Available", "PA"], list.map(m => [`<input type="checkbox" value="${m.id}">`, m.name, m.category, m.cost, m.covered ? "Yes" : "No", m.tier, m.available ? "Yes" : "No", m.needs_pa ? "Yes" : "No"]));
  if (!$("q").value) $("pamed").innerHTML = list.filter(m => m.needs_pa).map(m => `<option value="${m.id}">${m.name}</option>`).join("");
}
async function auth() {
  const list = await call("/prior-auth");
  $("auth").innerHTML = table(["Patient", "Medicine", "Status", "Reviewer / note", "Set"], list.map(a => [esc(a.patient), a.medicine, a.status, esc(`${a.reviewer} ${a.note}`),
    ["approved", "denied", "more_info"].map(s => `<button class="btn btn-sm btn-outline-secondary" onclick="review(${a.id},'${s}')">${s}</button>`).join(" ")]));
}
async function review(id, status) {
  await call(`/prior-auth/${id}/review`, {status, reviewer: $("reviewer").value, note: prompt("Note (optional)") || ""});
  auth();
}
$("patient").onchange = $("period").onchange = patientReport;
$("q").oninput = meds;
$("cmp").onclick = async () => {
  const ids = [...document.querySelectorAll("#meds input:checked")].map(x => x.value);
  const list = await call("/compare?ids=" + ids.join(","));
  $("compare").innerHTML = table(["Medicine", "Cost", "Extra vs cheapest", "Same group in dataset"], list.map(m => [m.name, m.cost, m.extra_cost, m.same_group.join(", ")]));
};
$("pareq").onclick = async () => { await call("/prior-auth", {patient_id: $("patient").value, medicine_id: $("pamed").value}); auth(); };
const submit = (id, path, extra) => $(id).onsubmit = async e => {
  e.preventDefault();
  await call(path, {...Object.fromEntries(new FormData(e.target)), ...extra?.()});
  e.target.reset(); say("Saved"); load();
};
submit("pform", "/patients");
submit("sform", "/schedules", () => ({patient_id: $("patient").value}));
$("aform").onsubmit = async e => {
  e.preventDefault();
  $("answer").textContent = (await call("/assistant", {question: e.target.question.value, patient_id: $("patient").value})).answer;
};
load();
setInterval(load, 60000);
