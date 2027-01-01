(function () {
  'use strict';
  const { $, html, render, run, loading, chart, COLORS, fmtDate, pill, sampleTag, local, formModal, toast, today, dataTable, cap } = UI;
  const tones = { taken: ['good', 'check-circle'], delayed: ['warn', 'clock'], missed: ['bad', 'x-circle'], partial: ['warn', 'circle-half'] };
  const badge = (s) => pill(cap(s), tones[s][0], tones[s][1]);
  const state = (r) => r.taken_doses === r.scheduled_doses ? 'taken' : r.taken_doses === 0 ? 'missed' : 'partial';
  let patients = [], history, doses;

  const doseRows = () => local.get('doses', SAMPLE.extras.doses);
  function drawDoses() {
    if (doses) return doses.update(doseRows());
    doses = dataTable($('#doses'), { rows: doseRows(), filters: [{ label: 'Status', value: (d) => d.status, options: ['taken', 'delayed', 'missed'] }], columns: [
      { label: 'Date', value: (d) => d.date, cell: (d) => fmtDate(d.date) }, { label: 'Time', value: (d) => d.time }, { label: 'Patient', value: (d) => d.patient },
      { label: 'Medicine', value: (d) => d.medicine }, { label: 'Status', value: (d) => d.status, cell: (d) => badge(d.status) }] });
  }

  async function load() {
    const chosen = Number($('#patient').value);
    const selected = chosen ? patients.filter((p) => p.id === chosen) : patients;
    const records = (await Promise.all(selected.map(async (p) => {
      const data = await Api.patientProfile(p.id);
      return data.adherence_records.map((r) => { const rx = data.prescriptions.find((x) => x.id === r.prescription_id); return { ...r, patient: p.full_name, medicine: rx?.medicine_name || '—' }; });
    }))).flat().sort((a, b) => b.record_date.localeCompare(a.record_date));

    const scheduled = records.reduce((n, r) => n + r.scheduled_doses, 0), taken = records.reduce((n, r) => n + r.taken_doses, 0);
    const stat = (icon, value, label, cls = '') => html`<div class="stat ${cls}"><i class="bi bi-${icon}"></i><div><b>${value}</b><span>${label}</span></div></div>`;
    const percent = scheduled ? Math.round(1000 * taken / scheduled) / 10 : null;
    render($('#stats'), [stat('heart-pulse', percent === null ? '—' : percent + '%', 'Adherence (all records)', percent !== null && percent < 80 ? 'bad' : ''),
      stat('calendar-check', scheduled, 'Doses scheduled'), stat('check-circle', taken, 'Doses taken'), stat('x-circle', scheduled - taken, 'Doses missed', scheduled - taken ? 'warn' : '')]);
    const days = {};
    records.forEach((r) => { const d = days[r.record_date] ||= [0, 0]; d[0] += r.taken_doses; d[1] += r.scheduled_doses - r.taken_doses; });
    const labels = Object.keys(days).sort().slice(-30);
    chart($('#doseChart'), 'bar', labels.map((d) => fmtDate(d).slice(0, 6)), [{ label: 'Taken', data: labels.map((d) => days[d][0]), color: COLORS.good }, { label: 'Missed', data: labels.map((d) => days[d][1]), color: COLORS.bad }], { stacked: true });
    chart($('#shareChart'), 'doughnut', ['Taken', 'Missed'], [{ data: [taken, scheduled - taken], colors: [COLORS.good, COLORS.bad] }]);
    if (history) history.update(records);
    else history = dataTable($('#history'), { rows: records, empty: 'No adherence records for this selection.', filters: [{ label: 'Status', value: state, options: ['taken', 'partial', 'missed'] }], columns: [
      { label: 'Date', value: (r) => r.record_date, cell: (r) => fmtDate(r.record_date) }, { label: 'Patient', value: (r) => r.patient }, { label: 'Medicine', value: (r) => r.medicine },
      { label: 'Doses', value: (r) => `${r.taken_doses}/${r.scheduled_doses}` }, { label: 'Status', value: state, cell: (r) => badge(state(r)) }] });
  }

  run(async () => {
    loading($('#history'));
    patients = await Api.patients();
    render($('#patient'), html`<option value="">All patients</option>${patients.map((p) => html`<option value="${p.id}">${p.full_name}</option>`)}`);
    render($('#doseTag'), sampleTag('The backend records daily counts only: no delayed status and no write endpoint.'));
    drawDoses();
    $('#patient').onchange = () => run(load);
    $('#logDose').onclick = () => formModal({
      title: 'Log a dose', note: 'Kept in this browser tab only: the backend has no endpoint for single doses.',
      fields: [
        { name: 'patient', label: 'Patient', type: 'select', required: true, options: [['', 'Choose…'], ...patients.map((p) => [p.full_name, p.full_name])] },
        { name: 'medicine', label: 'Medicine', required: true, maxlength: 100 },
        { name: 'date', label: 'Date', type: 'date', required: true, max: today(), value: today() },
        { name: 'time', label: 'Scheduled time', type: 'time', required: true },
        { name: 'status', label: 'Status', type: 'select', required: true, options: [['taken', 'Taken'], ['delayed', 'Delayed'], ['missed', 'Missed']] },
      ],
      async onSubmit(v) { const rows = doseRows(); local.set('doses', [{ id: rows.length + 1, ...v }, ...rows]); drawDoses(); toast('Dose logged in this tab.', 'info'); },
    });
    $('#logDose').disabled = false;
    await load();
  });
})();
