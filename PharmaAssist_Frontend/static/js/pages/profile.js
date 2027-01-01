(function () {
  'use strict';
  const { $, html, render, run, loading, me, cap, fmtTime, pill } = UI;
  run(async () => {
    loading($('#account')); loading($('#activity'));
    const [user, { activities }] = await Promise.all([me(), Api.activities()]);
    render($('#account'), html`<div class="card-body"><dl class="facts"><dt>Name</dt><dd>${user.full_name}</dd><dt>Email</dt><dd>${user.email}</dd><dt>Role</dt><dd>${pill(cap(user.role), 'info')}</dd><dt>Member since</dt><dd>${fmtTime(user.created_at)}</dd></dl><p class="form-text mt-3 mb-0">To change these details, ask your administrator. Editing is not available yet.</p></div>`);
    const mine = activities.filter((a) => a.user_name === user.full_name);
    render($('#activity'), mine.length ? html`<div class="card-body"><ul class="feed">${mine.map((a) => html`<li><i class="bi bi-clock-history text-secondary"></i><div>${cap(a.action)} ${a.entity_type}<small>${fmtTime(a.created_at)}</small></div></li>`)}</ul></div>` : html`<div class="empty">No recent activity.</div>`);
  });
})();
