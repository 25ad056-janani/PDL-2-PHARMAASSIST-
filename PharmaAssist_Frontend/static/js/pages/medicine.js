(function () {
  'use strict';
  const { $, html, render, run, loading, money, fmtDate, fmtTime, pill, daysUntil } = UI;
  const id = Number(new URLSearchParams(location.search).get('id'));
  async function load() {
    const [{ medicine: m }, { rows }] = await Promise.all([Api.medicine(id), Api.report('inventory')]);
    render($('#summary'), html`<section class="card mb-3"><div class="card-head"><h2 class="card-title fs-5">${m.name} ${pill(m.strength, 'info')}</h2><button class="btn btn-sm btn-outline-primary" id="edit" type="button">Edit</button></div>
      <div class="card-body"><dl class="facts"><dt>Generic name</dt><dd>${m.generic_name}</dd><dt>Form</dt><dd>${m.form}</dd><dt>Manufacturer</dt><dd>${m.manufacturer || '—'}</dd><dt>Unit price</dt><dd>${money(m.unit_price)}</dd><dt>Last updated</dt><dd>${fmtTime(m.updated_at)}</dd></dl></div></section>`);
    $('#edit').onclick = () => Forms.medicine(m, load);
    // The inventory report has no medicine id, so match on name and strength.
    const batches = rows.filter((r) => r.medicine_name === m.name && r.strength === m.strength);
    render($('#batches'), batches.length ? html`<div class="table-responsive"><table class="table"><thead><tr><th>Batch</th><th>Quantity</th><th>Reorder level</th><th>Expiry</th><th>Status</th></tr></thead><tbody>${batches.map((b) => html`<tr><td>${b.batch_number}</td><td>${b.quantity}</td><td>${b.reorder_level}</td><td>${fmtDate(b.expiry_date)}</td><td>${daysUntil(b.expiry_date) < 0 ? pill('Expired', 'bad') : b.quantity <= b.reorder_level ? pill('Low stock', 'warn') : pill('In stock', 'good')}</td></tr>`)}</tbody></table></div>` : html`<div class="empty">No stock batches recorded.</div>`);
  }
  run(async () => {
    if (!id) throw new ApiError('No medicine selected. Open one from the medicine list.', 404);
    loading($('#summary'));
    await load();
  });
})();
