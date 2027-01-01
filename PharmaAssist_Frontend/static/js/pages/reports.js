(function () {
  'use strict';
  const { $, html, render, run, loading, dataTable, handleForm, cap, downloadCsv, busy } = UI;
  let shown = null;

  async function show() {
    const kind = $('#kind').value;
    const patientId = ['patients', 'adherence'].includes(kind) ? $('#patient').value : '';
    loading($('#table'));
    const report = await Api.report(kind, patientId);
    shown = { kind, patientId, ...report };
    $('#reportTitle').textContent = report.title;
    dataTable($('#table'), { rows: report.rows.map((r, i) => ({ ...r, id: i + 1 })), empty: 'No records.', columns: report.columns.map((c) => ({ label: cap(c), value: (r) => r[c] ?? '' })) });
  }

  run(async () => {
    render($('#pdf'), Api.demo ? html`<i class="bi bi-printer"></i> Print page / save PDF` : html`<i class="bi bi-filetype-pdf"></i> Download PDF`);
    const patients = await Api.patients();
    render($('#patient'), html`<option value="">All patients</option>${patients.map((p) => html`<option value="${p.id}">${p.full_name}</option>`)}`);
    $('#kind').onchange = () => $('#patientField').classList.toggle('d-none', !['patients', 'adherence'].includes($('#kind').value));
    handleForm($('#reportForm'), show);
    $('#csv').onclick = () => {
      if (!shown) return;
      if (Api.demo) downloadCsv(`${shown.kind}_report.csv`, shown.columns, shown.rows);
      else location.assign(Api.reportUrl(shown.kind, 'csv', shown.patientId));
    };
    $('#pdf').onclick = () => {
      if (!shown) return;
      if (Api.demo) window.print();
      else location.assign(Api.reportUrl(shown.kind, 'pdf', shown.patientId));
    };
    $('#reportForm [type=submit]').disabled = false;
    await show();
  });
})();
