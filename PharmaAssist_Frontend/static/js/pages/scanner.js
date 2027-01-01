(function () {
  'use strict';
  const { $, html, render, run, loading, handleForm, toast, today, fmtTime, sampleTag } = UI;
  const form = $('#uploadForm'), verify = $('#verifyForm'), input = $('#file'), drop = $('#drop');
  let current = null, objectUrl = null, patients = [], medicines = [];

  function preview() {
    const file = input.files[0];
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = file ? URL.createObjectURL(file) : null;
    render($('#preview'), !file ? '' : html`${/\.pdf$/i.test(file.name) ? html`<embed src="${objectUrl}" type="application/pdf" title="Prescription preview">` : html`<img src="${objectUrl}" alt="Prescription preview">`}<div class="small text-secondary">${file.name} · ${(file.size / 1024).toFixed(0)} KB</div>`);
  }
  const fileError = () => {
    const file = input.files[0];
    if (!file) return 'Choose a prescription file.';
    if (!/\.(png|jpe?g|pdf)$/i.test(file.name)) return 'Only PNG, JPG and PDF files are allowed.';
    if (file.size > 5 * 1024 * 1024) return 'The file must be 5 MB or smaller.';
    return '';
  };

  function open(rx, patientName) {
    current = rx;
    verify.reset();
    verify.classList.remove('d-none');
    $('#verifyHint').textContent = `Prescription ${rx.id} for ${patientName}`;
    $('#verifyHint').className = 'fw-semibold mb-2';
    $('#start').value = today();
    if (Api.demo) {
      const ocr = SAMPLE.extras.ocr;
      render($('#ocrTag'), sampleTag('The backend has no OCR endpoint yet.'));
      render($('#ocrNote'), html`Example of extracted text (not read from your file):<pre class="mb-0">${ocr.text}</pre>`);
      $('#medicine').value = medicines.find((m) => m.name === ocr.medicine)?.id ?? '';
      $('#dosage').value = ocr.dosage;
      $('#frequency').value = ocr.frequency;
    } else {
      render($('#ocrNote'), html`Automatic text extraction is not available from the backend yet. Read the <a href="${Api.prescriptionFileUrl(rx.id)}" target="_blank" rel="noopener">uploaded file</a> and type the details.`);
    }
    verify.scrollIntoView({ block: 'nearest' });
  }

  async function loadQueue() {
    const histories = await Promise.all(patients.map(async (p) => (await Api.medicationHistory(p.id)).history.filter((r) => r.status === 'pending_ocr').map((r) => ({ ...r, patient: p.full_name }))));
    const queue = histories.flat();
    render($('#queue'), queue.length ? html`<div class="table-responsive"><table class="table"><thead><tr><th>Prescription</th><th>Patient</th><th>Uploaded</th><th></th></tr></thead><tbody>${queue.map((r) => html`<tr><td>#${r.id}</td><td>${r.patient}</td><td>${fmtTime(r.created_at)}</td><td><button class="btn btn-sm btn-outline-primary" type="button" data-id="${r.id}">Review</button></td></tr>`)}</tbody></table></div>` : html`<div class="empty">Nothing is waiting.</div>`);
    $('#queue').onclick = (e) => { const b = e.target.closest('[data-id]'); if (b) { const r = queue.find((x) => x.id === Number(b.dataset.id)); open(r, r.patient); } };
  }

  run(async () => {
    loading($('#queue'));
    [patients, medicines] = await Promise.all([Api.patients(), Api.medicines()]);
    render($('#patient'), html`<option value="">Choose a patient…</option>${patients.map((p) => html`<option value="${p.id}">${p.full_name} (${p.patient_code})</option>`)}`);
    render($('#medicine'), html`<option value="">Choose a medicine…</option>${medicines.map((m) => html`<option value="${m.id}">${m.name} ${m.strength} (${m.generic_name})</option>`)}`);
    input.addEventListener('change', preview);
    ['dragover', 'dragleave', 'drop'].forEach((type) => drop.addEventListener(type, (e) => {
      e.preventDefault();
      drop.classList.toggle('over', type === 'dragover');
      if (type === 'drop' && e.dataTransfer.files.length) { input.files = e.dataTransfer.files; preview(); }
    }));
    handleForm(form, async (v) => {
      const body = new FormData();
      body.append('file', input.files[0]);
      const { prescription } = await Api.uploadPrescription(Number(v.patient_id), body);
      toast('Prescription uploaded.');
      open(prescription, patients.find((p) => p.id === Number(v.patient_id)).full_name);
      await loadQueue();
    }, () => fileError() ? { file: fileError() } : {});
    handleForm(verify, async (v) => {
      await Api.editPrescription(current.id, { medicine_id: Number(v.medicine_id), dosage: v.dosage, frequency: v.frequency, start_date: v.start_date, end_date: v.end_date || null, status: 'active' });
      toast('Prescription verified and active.');
      verify.classList.add('d-none');
      $('#verifyHint').textContent = 'Upload a prescription, or pick one waiting below.';
      $('#verifyHint').className = 'empty';
      render($('#ocrTag'), '');
      form.reset(); preview();
      await loadQueue();
    }, (v) => v.end_date && v.end_date < v.start_date ? { end_date: 'End date cannot be before the start date.' } : {});
    $('#uploadForm [type=submit]').disabled = false;
    await loadQueue();
  });
})();
