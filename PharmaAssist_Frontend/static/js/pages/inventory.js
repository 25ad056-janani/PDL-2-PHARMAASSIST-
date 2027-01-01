(function () {
  'use strict';
  const { $, html, render, run, loading, dataTable, formModal, toast, chart, COLORS, fmtDate, fmtTime, daysUntil, pill,  local, today } = UI;
  let server = [], table;

  /* Batches come from the inventory report. Stock in/out has no endpoint, so movements are
     replayed on top of them in this browser tab only. */
  const key = (b) => `${b.medicine_name}|${b.strength}|${b.batch_number}`;
  function batches() {
    const map = new Map(server.map((b) => [key(b), { ...b }]));
    local.get('moves', []).forEach((m) => {
      const b = map.get(key(m)) || { medicine_name: m.medicine_name, strength: m.strength, batch_number: m.batch_number, quantity: 0, reorder_level: m.reorder_level, expiry_date: m.expiry_date };
      b.quantity = Math.max(0, b.quantity + (m.type === 'in' ? m.units : -m.units));
      map.set(key(m), b);
    });
    return [...map.values()].map((b, i) => ({ ...b, id: i + 1 }));
  }
  const status = (b) => b.quantity > 0 && daysUntil(b.expiry_date) < 0 ? 'Expired' : b.quantity <= b.reorder_level ? 'Low stock' : daysUntil(b.expiry_date) <= 90 ? 'Expiring' : 'Healthy';
  const tone = { Expired: 'bad', 'Low stock': 'warn', Expiring: 'warn', Healthy: 'good' };
  const feed = (rows, line, empty) => rows.length ? html`<div class="card-body"><ul class="feed">${rows.map(line)}</ul></div>` : html`<div class="empty">${empty}</div>`;

  function draw() {
    const rows = batches();
    const expiry = rows.filter((b) => b.quantity > 0 && daysUntil(b.expiry_date) <= 90).sort((a, b) => a.expiry_date.localeCompare(b.expiry_date));
    const low = rows.filter((b) => b.quantity <= b.reorder_level);
    const stat = (icon, value, label, cls = '') => html`<div class="stat ${cls}"><i class="bi bi-${icon}"></i><div><b>${value}</b><span>${label}</span></div></div>`;
    render($('#stats'), [stat('boxes', rows.reduce((n, b) => n + b.quantity, 0), 'Units in stock'), stat('layers', rows.length, 'Batches'),
      stat('arrow-down-circle', low.length, 'Low-stock batches', low.length ? 'warn' : ''), stat('hourglass-split', expiry.length, 'Expired or expiring', expiry.length ? 'bad' : '')]);
    chart($('#stockChart'), 'bar', rows.map((b) => `${b.medicine_name} ${b.batch_number}`), [{ label: 'In stock', data: rows.map((b) => b.quantity), color: COLORS.blue }, { label: 'Reorder level', data: rows.map((b) => b.reorder_level), color: COLORS.yellow }]);
    if (table) table.update(rows);
    else table = dataTable($('#table'), { rows, filters: [{ label: 'Status', value: status, options: Object.keys(tone) }], columns: [
      { label: 'Medicine', value: (b) => `${b.medicine_name} ${b.strength}` }, { label: 'Batch', value: (b) => b.batch_number },
      { label: 'Quantity', value: (b) => b.quantity }, { label: 'Reorder level', value: (b) => b.reorder_level },
      { label: 'Expiry', value: (b) => b.expiry_date, cell: (b) => fmtDate(b.expiry_date) },
      { label: 'Status', value: status, cell: (b) => pill(status(b), tone[status(b)]) }] });
    render($('#expiry'), feed(expiry, (b) => html`<li><div class="flex-grow-1">${b.medicine_name} · ${b.batch_number}<small>${fmtDate(b.expiry_date)}</small></div><div>${daysUntil(b.expiry_date) < 0 ? pill('Expired', 'bad') : pill(`${daysUntil(b.expiry_date)} days left`, 'warn')}</div></li>`, 'Nothing expires within 90 days.'));
    render($('#low'), feed(low, (b) => html`<li><div class="flex-grow-1">${b.medicine_name} · ${b.batch_number}<small>Reorder level ${b.reorder_level}</small></div><div>${pill(`${b.quantity} left`, 'warn')}</div></li>`, 'All batches are above their reorder level.'));
    const moves = local.get('moves', []);
    render($('#moves'), feed([...moves].reverse(), (m) => html`<li><div class="flex-grow-1">${m.type === 'in' ? 'Stock in' : 'Stock out'}: ${m.units} units of ${m.medicine_name} (${m.batch_number})<small>${fmtTime(m.at)}${m.reason ? ' · ' + m.reason : ''}</small></div></li>`, 'No movements recorded in this session.'));
  }

  function move(type, medicines) {
    const rows = batches();
    const outRows = rows.filter((b) => b.quantity > 0);
    const fields = type === 'in' ? [
      { name: 'medicine', label: 'Medicine', type: 'select', required: true, options: [['', 'Choose…'], ...medicines.map((m) => [m.id, `${m.name} ${m.strength}`])] },
      { name: 'batch_number', label: 'Batch number', required: true, maxlength: 50 },
      { name: 'units', label: 'Units received', type: 'number', required: true, min: 1, max: 100000, step: 1 },
      { name: 'expiry_date', label: 'Expiry date', type: 'date', required: true, min: today(), message: 'Do not receive expired stock.' },
      { name: 'reorder_level', label: 'Reorder level', type: 'number', required: true, min: 0, step: 1, value: 10 },
      { name: 'reason', label: 'Note', maxlength: 100 },
    ] : [
      { name: 'batch', label: 'Batch', type: 'select', required: true, full: true, options: [['', 'Choose…'], ...outRows.map((b) => [b.id, `${b.medicine_name} ${b.strength} · ${b.batch_number} (${b.quantity} in stock)`])] },
      { name: 'units', label: 'Units removed', type: 'number', required: true, min: 1, step: 1 },
      { name: 'reason', label: 'Reason', required: true, maxlength: 100 },
    ];
    formModal({
      title: type === 'in' ? 'Stock in' : 'Stock out', fields,
      note: 'The backend has no stock endpoint yet, so this is kept in this browser tab only.',
      check: (v) => { const b = rows.find((x) => x.id === Number(v.batch)); return type === 'out' && b && Number(v.units) > b.quantity ? { units: `Only ${b.quantity} units are in this batch.` } : {}; },
      async onSubmit(v) {
        const med = medicines.find((m) => m.id === Number(v.medicine));
        const source = type === 'in' ? { medicine_name: med.name, strength: med.strength, batch_number: v.batch_number, expiry_date: v.expiry_date, reorder_level: Number(v.reorder_level) } : rows.find((x) => x.id === Number(v.batch));
        local.set('moves', [...local.get('moves', []), { ...source, type, units: Number(v.units), reason: v.reason, at: new Date().toISOString().slice(0, 19).replace('T', ' ') }]);
        draw();
        toast('Movement recorded in this tab (not saved to the server).', 'info');
      },
    });
  }

  run(async () => {
    loading($('#table'));
    const [report, medicines] = await Promise.all([Api.report('inventory'), Api.medicines()]);
    server = report.rows;
    render($('#moveTag'), pill('Stock in/out stays in this tab', 'warn', 'exclamation-circle'));
    draw();
    $('#stockIn').disabled = $('#stockOut').disabled = false;
    $('#stockIn').onclick = () => move('in', medicines);
    $('#stockOut').onclick = () => move('out', medicines);
  });
})();
