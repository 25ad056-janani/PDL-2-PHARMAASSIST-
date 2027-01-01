(function () {
  'use strict';
  const { $, BASE, html, render, run, loading, dataTable, handleForm, fmtDate, daysUntil, pill, today } = UI;
  const tones = { Overdue: 'bad', 'Due this week': 'warn', Scheduled: 'info', Refilled: 'good' };
  const status = (r) => r.refilled_date ? 'Refilled' : daysUntil(r.due_date) < 0 ? 'Overdue' : daysUntil(r.due_date) <= 7 ? 'Due this week' : 'Scheduled';

  run(async () => {
    $('#from').value = today();
    handleForm($('#planForm'), async (v) => {
      const days = Math.floor(Number(v.quantity) / Number(v.per_day));
      const end = new Date(v.from + 'T00:00:00');
      end.setDate(end.getDate() + days);
      const iso = `${end.getFullYear()}-${String(end.getMonth() + 1).padStart(2, '0')}-${String(end.getDate()).padStart(2, '0')}`;
      $('#planResult').textContent = `Supply lasts ${days} full days. It runs out on ${fmtDate(iso)}; plan the refill a few days before.`;
    });
    loading($('#table'));
    const patients = await Api.patients();
    const rows = (await Promise.all(patients.map(async (p) => (await Api.medicationHistory(p.id)).history.flatMap((h) => h.refills.map((f) => ({ ...f, patient: p.full_name, patient_id: p.id, medicine: h.medicine_name || '—' })))))).flat().sort((a, b) => a.due_date.localeCompare(b.due_date));
    const stat = (icon, label, cls) => { const n = rows.filter((r) => status(r) === label).length; return html`<div class="stat ${n ? cls : ''}"><i class="bi bi-${icon}"></i><div><b>${n}</b><span>${label}</span></div></div>`; };
    render($('#stats'), [stat('exclamation-circle', 'Overdue', 'bad'), stat('calendar-week', 'Due this week', 'warn'), stat('calendar3', 'Scheduled', ''), stat('check2-all', 'Refilled', '')]);
    dataTable($('#table'), { rows, empty: 'No refill records.', filters: [{ label: 'Status', value: status, options: Object.keys(tones) }], columns: [
      { label: 'Patient', value: (r) => r.patient, cell: (r) => html`<a href="${BASE}/patient?id=${r.patient_id}">${r.patient}</a>` },
      { label: 'Medicine', value: (r) => r.medicine }, { label: 'Due date', value: (r) => r.due_date, cell: (r) => fmtDate(r.due_date) },
      { label: 'Quantity', value: (r) => r.quantity }, { label: 'Status', value: status, cell: (r) => pill(status(r), tones[status(r)]) }] });
  });
})();
