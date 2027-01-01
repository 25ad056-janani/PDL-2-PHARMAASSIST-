(function () {
  'use strict';
  const { $, html, render, run, loading, dataTable, handleForm, money, pill, sampleTag, chart, COLORS } = UI;
  const { plans, coverage } = SAMPLE.extras;

  run(async () => {
    loading($('#table'));
    const medicines = await Api.medicines();
    const priceOf = (generic, brand) => medicines.find((m) => m.generic_name === generic && m.name === brand)?.unit_price;
    render($('#tag'), sampleTag('The backend has no formulary endpoint yet.'));
    dataTable($('#table'), {
      rows: coverage.map((c, i) => ({ ...c, id: i + 1, plan: plans.find((p) => p.id === c.plan_id).name })),
      filters: [{ label: 'Plan', value: (c) => c.plan }, { label: 'Tier', value: (c) => c.tier }],
      columns: [
        { label: 'Medicine', value: (c) => `${c.brand} (${c.generic_name})` }, { label: 'Plan', value: (c) => c.plan }, { label: 'Tier', value: (c) => c.tier },
        { label: 'Copay', value: (c) => c.copay, cell: (c) => money(c.copay) },
        { label: 'Unit price', value: (c) => priceOf(c.generic_name, c.brand), cell: (c) => priceOf(c.generic_name, c.brand) === undefined ? '—' : money(priceOf(c.generic_name, c.brand)) },
        { label: 'Prior authorisation', value: (c) => c.prior_auth ? 'Required' : 'Not required', cell: (c) => c.prior_auth ? pill('Required', 'warn') : pill('Not required', 'good') },
      ],
    });
    const options = html`<option value="">Choose…</option>${medicines.map((m) => html`<option value="${m.id}">${m.name} ${m.strength} (${m.generic_name})</option>`)}`;
    render($('#a'), options); render($('#b'), options);
    render($('#plan'), plans.map((p) => html`<option value="${p.id}">${p.name}</option>`));
    handleForm($('#compareForm'), async (v) => {
      const picked = [v.a, v.b].map((id) => medicines.find((m) => m.id === Number(id)));
      const cover = picked.map((m) => coverage.find((c) => c.plan_id === Number(v.plan) && c.generic_name === m.generic_name));
      const monthly = picked.map((m) => Math.round(m.unit_price * Number(v.units) * 100) / 100);
      const row = (label, fn) => html`<tr><th scope="row">${label}</th>${picked.map((m, i) => html`<td>${fn(m, i)}</td>`)}</tr>`;
      render($('#comparison'), html`<div class="table-responsive"><table class="table table-bordered"><thead><tr><th></th>${picked.map((m) => html`<th>${m.name} ${m.strength}</th>`)}</tr></thead><tbody>
        ${row('Generic', (m) => m.generic_name)}${row('Form', (m) => m.form)}${row('Unit price', (m) => money(m.unit_price))}${row('Monthly list cost', (m, i) => money(monthly[i]))}
        ${row('Covered (sample)', (m, i) => cover[i] ? pill(`Tier ${cover[i].tier}`, 'good') : pill('Not listed', 'bad'))}${row('Copay (sample)', (m, i) => cover[i] ? money(cover[i].copay) : '—')}</tbody></table></div>
        ${picked[0].generic_name !== picked[1].generic_name ? html`<p class="text-secondary small">These have different active ingredients, so they are not substitutes for each other.</p>` : ''}`);
      $('#costBox').classList.remove('d-none');
      chart($('#costChart'), 'bar', picked.map((m) => `${m.name} ${m.strength}`), [{ label: 'Monthly list cost (₹)', data: monthly, color: COLORS.blue }]);
    }, (v) => v.a && v.a === v.b ? { b: 'Choose a different medicine.' } : {});
    $('#compareForm [type=submit]').disabled = false;
  });
})();
