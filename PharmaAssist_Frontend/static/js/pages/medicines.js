(function () {
  'use strict';
  const { $, BASE, html, run, loading, dataTable, confirmAction, toast, money, me } = UI;
  let table;
  async function load() {
    const rows = await Api.medicines();
    if (table) return table.update(rows);
    const user = await me();
    table = dataTable($('#table'), {
      rows,
      filters: [{ label: 'Form', value: (m) => m.form }, { label: 'Manufacturer', value: (m) => m.manufacturer }],
      columns: [
        { label: 'Brand', value: (m) => m.name, cell: (m) => html`<a class="fw-semibold" href="${BASE}/medicine?id=${m.id}">${m.name}</a>` },
        { label: 'Generic', value: (m) => m.generic_name },
        { label: 'Strength', value: (m) => m.strength },
        { label: 'Form', value: (m) => m.form },
        { label: 'Manufacturer', value: (m) => m.manufacturer || '—' },
        { label: 'Unit price', value: (m) => m.unit_price, cell: (m) => money(m.unit_price) },
        { label: 'Actions', cell: (m) => html`<div class="btn-group btn-group-sm">
          <a class="btn btn-outline-secondary" href="${BASE}/medicine?id=${m.id}" aria-label="View ${m.name}"><i class="bi bi-eye"></i></a>
          <button class="btn btn-outline-secondary" type="button" data-edit aria-label="Edit ${m.name}"><i class="bi bi-pencil"></i></button>
          ${user.role === 'staff' ? '' : html`<button class="btn btn-outline-danger" type="button" data-delete aria-label="Delete ${m.name}"><i class="bi bi-trash"></i></button>`}</div>` },
      ],
    });
  }
  run(async () => {
    loading($('#table'));
    $('#add').onclick = () => Forms.medicine(null, load);
    $('#table').addEventListener('click', (e) => {
      const button = e.target.closest('[data-edit],[data-delete]');
      if (!button) return;
      const m = table.rowOf(button);
      if (button.hasAttribute('data-edit')) Forms.medicine(m, load);
      else confirmAction({ title: 'Delete medicine', message: `Delete ${m.name} ${m.strength}? This is refused while stock or prescriptions use it.`,
        onConfirm: async () => { await Api.deleteMedicine(m.id); toast('Medicine deleted.'); await load(); } });
    });
    await load();
  });
})();
