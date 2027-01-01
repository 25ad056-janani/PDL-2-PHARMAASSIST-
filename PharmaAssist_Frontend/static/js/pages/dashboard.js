(function () {
  'use strict';
  const { $, BASE, html, render, run, loading, chart, COLORS, fmtDate, fmtTime, daysUntil, cap, pill } = UI;
  const stat = (icon, value, label, href, tone = '') => html`<a class="stat ${tone}" href="${BASE + href}"><i class="bi bi-${icon}"></i><div><b>${value}</b><span>${label}</span></div></a>`;

  run(async () => {
    ['#stats', '#activities', '#alerts'].forEach((s) => loading($(s)));
    const [summary, adherence, { activities }, { rows }] = await Promise.all([Api.summary(), Api.adherence(), Api.activities(), Api.report('inventory')]);
    const low = rows.filter((r) => r.quantity <= r.reorder_level);
    render($('#stats'), [
      stat('people', summary.total_patients, 'Total patients', '/patients'),
      stat('capsule', summary.total_medicines, 'Total medicines', '/medicines'),
      stat('box-seam', low.length, 'Low-stock batches', '/inventory', low.length ? 'warn' : ''),
      stat('hourglass-split', summary.expiring_medicines, 'Medicines expiring in 90 days', '/inventory', summary.expiring_medicines ? 'warn' : ''),
      stat('heart-pulse', adherence.overall_percent === null ? '—' : adherence.overall_percent + '%', 'Adherence, 30 days', '/adherence'),
      stat('exclamation-triangle', summary.patients_requiring_attention, 'Patients needing attention', '/patients', summary.patients_requiring_attention ? 'bad' : ''),
      stat('arrow-repeat', summary.upcoming_refills, 'Refills due in 7 days', '/refills'),
      stat('clipboard2-check', summary.pending_reviews, 'Pending reviews', '/patients'),
    ]);
    chart($('#adherenceChart'), 'line', adherence.labels.map((d) => fmtDate(d).slice(0, 6)), [{ label: 'Adherence', data: adherence.values, color: COLORS.blue }], { suffix: '%', max: 100 });
    const expired = rows.filter((r) => r.quantity > 0 && daysUntil(r.expiry_date) < 0);
    const lowOk = low.filter((r) => !expired.includes(r));
    chart($('#stockChart'), 'doughnut', ['Healthy', 'Low stock', 'Expired'], [{ data: [rows.length - expired.length - lowOk.length, lowOk.length, expired.length], colors: [COLORS.good, COLORS.warn, COLORS.bad] }]);
    render($('#activities'), activities.length ? html`<div class="card-body"><ul class="feed">${activities.slice(0, 8).map((a) => html`<li><i class="bi bi-clock-history text-secondary"></i><div>${a.user_name || 'A user'} ${a.action} ${a.entity_type}<small>${fmtTime(a.created_at)}</small></div></li>`)}</ul></div>` : html`<div class="empty">No activity yet.</div>`);
    const alerts = rows.filter((r) => r.quantity <= r.reorder_level || (r.quantity > 0 && daysUntil(r.expiry_date) <= 90));
    render($('#alerts'), alerts.length ? html`<div class="card-body"><ul class="feed">${alerts.map((r) => html`<li><div class="flex-grow-1">${r.medicine_name} ${r.strength}<small>${r.batch_number} · ${r.quantity} units · expires ${fmtDate(r.expiry_date)}</small></div><div>${daysUntil(r.expiry_date) < 0 ? pill('Expired', 'bad') : r.quantity <= r.reorder_level ? pill('Low stock', 'warn') : pill('Expiring', 'warn')}</div></li>`)}</ul></div>` : html`<div class="empty">No stock alerts.</div>`);
  });
})();
