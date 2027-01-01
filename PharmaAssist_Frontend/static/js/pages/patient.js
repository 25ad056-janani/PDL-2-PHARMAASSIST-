(function () {
  'use strict';
  const { $, BASE, html, render, run, loading, pill, fmtDate, fmtTime, age, cap, confirmAction, toast, me } = UI;
  const id = Number(new URLSearchParams(location.search).get('id'));
  const tone = { active: 'good', completed: 'info', cancelled: '', pending_ocr: 'warn', pending: 'warn', approved: 'good', denied: 'bad' };
  const table = (heads, rows, empty) => rows.length ? html`<div class="table-responsive"><table class="table"><thead><tr>${heads.map((h) => html`<th>${h}</th>`)}</tr></thead><tbody>${rows.map((r) => html`<tr>${r.map((c) => html`<td>${c}</td>`)}</tr>`)}</tbody></table></div>` : html`<div class="empty">${empty}</div>`;

  run(async () => {
    if (!id) throw new ApiError('No patient selected. Open one from the patient list.', 404);
    loading($('#summary'));
    const [user, medicines] = await Promise.all([me(), Api.medicines()]);
    const medName = (m) => { const x = medicines.find((y) => y.id === m); return x ? `${x.name} ${x.strength}` : '—'; };

    async function load() {
      const [data, { history }] = await Promise.all([Api.patientProfile(id), Api.medicationHistory(id)]);
      const p = data.patient;
      render($('#summary'), html`<section class="card mb-3"><div class="card-head"><h2 class="card-title fs-5">${p.full_name} ${pill(p.patient_code, 'info')}</h2>
        <div class="d-flex gap-2"><button class="btn btn-sm btn-outline-primary" id="edit" type="button">Edit</button>${user.role === 'staff' ? '' : html`<button class="btn btn-sm btn-outline-danger" id="delete" type="button">Delete</button>`}</div></div>
        <div class="card-body"><dl class="facts"><dt>Date of birth</dt><dd>${fmtDate(p.date_of_birth)} (${age(p.date_of_birth)} years)</dd><dt>Gender</dt><dd>${cap(p.gender)}</dd><dt>Phone</dt><dd>${p.phone || '—'}</dd><dt>Email</dt><dd>${p.email || '—'}</dd><dt>Allergies</dt><dd>${p.allergies ? pill(p.allergies, 'bad', 'exclamation-triangle') : 'None recorded'}</dd><dt>Formulary plan</dt><dd>${p.formulary_plan_id ?? '—'}</dd></dl></div></section>`);
      $('#edit').onclick = () => Forms.patient(p, load);
      if ($('#delete')) $('#delete').onclick = () => confirmAction({ title: 'Delete patient', message: `Delete ${p.full_name} and all related records?`, onConfirm: async () => { await Api.deletePatient(id); location.assign(BASE + '/patients'); } });

      render($('#rx'), table(['Medicine', 'Dosage', 'Frequency', 'Start', 'Status', ''], data.prescriptions.map((r) => [
        medName(r.medicine_id), r.dosage || '—', r.frequency || '—', fmtDate(r.start_date), pill(cap(r.status), tone[r.status]),
        html`<button class="btn btn-sm btn-outline-secondary" type="button" data-rx="${r.id}">Edit</button>${r.upload_filename && !Api.demo ? html` <a class="btn btn-sm btn-outline-secondary" target="_blank" rel="noopener" href="${Api.prescriptionFileUrl(r.id)}">File</a>` : ''}`,
      ]), 'No prescriptions yet.'));
      $('#rx').onclick = (e) => { const b = e.target.closest('[data-rx]'); if (b) Forms.prescription(id, data.prescriptions.find((r) => r.id === Number(b.dataset.rx)), medicines, load); };
      $('#addRx').onclick = () => Forms.prescription(id, null, medicines, load);

      render($('#refill'), table(['Medicine', 'Due date', 'Quantity', 'Refilled'], history.flatMap((h) => h.refills.map((f) => [medName(h.medicine_id), fmtDate(f.due_date), f.quantity, f.refilled_date ? fmtDate(f.refilled_date) : pill('Not yet', 'warn')])), 'No refill records.'));
      render($('#adh'), table(['Date', 'Medicine', 'Taken', 'Scheduled'], [...data.adherence_records].reverse().map((a) => [fmtDate(a.record_date), medName(data.prescriptions.find((r) => r.id === a.prescription_id)?.medicine_id), a.taken_doses, a.scheduled_doses]), 'No adherence records.'));
      render($('#pa'), table(['Medicine', 'Status', 'Requested', 'Notes'], data.prior_authorizations.map((a) => [medName(a.medicine_id), pill(cap(a.status), tone[a.status]), fmtTime(a.requested_at), a.notes || '—']), 'No prior authorisations.'));
      render($('#rev'), table(['Created', 'Status', 'Notes'], data.reviews.map((r) => [fmtTime(r.created_at), pill(cap(r.status), r.status === 'pending' ? 'warn' : 'good'), r.notes || '—']), 'No pharmacist reviews.'));
    }
    await load();
  });
})();
