(function () {
  'use strict';
  const { $, BASE, html, run, loading, dataTable, confirmAction, toast, age, cap, me } = UI;
  let table;
  async function load() {
    const rows = await Api.patients();
    if (table) return table.update(rows);
    const user = await me();
    table = dataTable($('#table'), {
      rows, query: new URLSearchParams(location.search).get('q') || '',
      filters: [{ label: 'Gender', value: (p) => p.gender }],
      columns: [
        { label: 'Code', value: (p) => p.patient_code },
        { label: 'Name', value: (p) => p.full_name, cell: (p) => html`<a class="fw-semibold" href="${BASE}/patient?id=${p.id}">${p.full_name}</a>` },
        { label: 'Age', value: (p) => age(p.date_of_birth) },
        { label: 'Gender', value: (p) => cap(p.gender) },
        { label: 'Allergies', value: (p) => p.allergies || '—' },
        { label: 'Actions', cell: (p) => html`<div class="btn-group btn-group-sm">
          <a class="btn btn-outline-secondary" href="${BASE}/patient?id=${p.id}" aria-label="View ${p.full_name}"><i class="bi bi-eye"></i></a>
          <button class="btn btn-outline-secondary" type="button" data-edit aria-label="Edit ${p.full_name}"><i class="bi bi-pencil"></i></button>
          ${user.role === 'staff' ? '' : html`<button class="btn btn-outline-danger" type="button" data-delete aria-label="Delete ${p.full_name}"><i class="bi bi-trash"></i></button>`}</div>` },
      ],
    });
  }
  run(async () => {
    loading($('#table'));
    $('#add').onclick = () => Forms.patient(null, load);
    $('#table').addEventListener('click', (e) => {
      const button = e.target.closest('[data-edit],[data-delete]');
      if (!button) return;
      const p = table.rowOf(button);
      if (button.hasAttribute('data-edit')) Forms.patient(p, load);
      else confirmAction({ title: 'Delete patient', message: `Delete ${p.full_name}? Their prescriptions, records and uploads are removed too.`,
        onConfirm: async () => { await Api.deletePatient(p.id); toast('Patient deleted.'); await load(); } });
    });
    await load();
  });
})();
