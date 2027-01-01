(function () {
  'use strict';
  const { $, $$, html, render, run, loading, fmtTime, cap, pill, formModal, toast, refreshUnread, busy } = UI;
  let items = [];

  async function load() {
    const view = $('#view').value;
    const data = view === 'history' ? await Api.notificationHistory() : await Api.notifications();
    items = view === 'unread' ? data.notifications.filter((n) => !n.read_at) : data.notifications;
    render($('#list'), items.length ? html`<div class="card-body"><ul class="feed">${items.map((n) => html`<li><i class="bi bi-${n.read_at ? 'envelope-open' : 'envelope-fill'} text-secondary"></i>
      <div class="flex-grow-1"><span class="${n.read_at ? '' : 'fw-bold'}">${n.title}</span> ${pill(cap(n.category), 'info')} ${n.deleted_at ? pill('Deleted') : ''}<div>${n.message}</div><small>${fmtTime(n.created_at)}</small></div>
      ${view === 'history' ? '' : html`<div class="d-flex gap-1 align-items-start">${n.read_at ? '' : html`<button class="btn btn-sm btn-outline-secondary" type="button" data-read="${n.id}" aria-label="Mark as read"><i class="bi bi-check2"></i></button>`}<button class="btn btn-sm btn-outline-danger" type="button" data-remove="${n.id}" aria-label="Delete"><i class="bi bi-trash"></i></button></div>`}</li>`)}</ul></div>` : html`<div class="empty">No notifications here.</div>`);
    await refreshUnread();
  }

  run(async () => {
    loading($('#list'));
    $('#view').onchange = () => run(load);
    $('#list').onclick = (e) => {
      const b = e.target.closest('[data-read],[data-remove]');
      if (b) run(async () => {
        await (b.dataset.read ? Api.readNotification(b.dataset.read) : Api.deleteNotification(b.dataset.remove));
        toast(b.dataset.read ? 'Marked as read.' : 'Notification deleted.');
        await load();
      });
    };
    $('#readAll').onclick = (e) => run(() => busy(e.currentTarget || $('#readAll'), async () => {
      const unread = (await Api.notifications()).notifications.filter((n) => !n.read_at);
      for (const n of unread) await Api.readNotification(n.id);
      toast(unread.length ? 'All marked as read.' : 'There is nothing unread.');
      await load();
    }));
    $('#add').onclick = () => formModal({ title: 'New notification',
      fields: [{ name: 'title', label: 'Title', required: true, maxlength: 100 },
        { name: 'category', label: 'Category', type: 'select', required: true, options: ['general', 'refill', 'adherence', 'expiry', 'review'].map((c) => [c, cap(c)]) },
        { name: 'message', label: 'Message', type: 'textarea', required: true, maxlength: 1000, full: true }],
      async onSubmit(v) { await Api.addNotification(v); toast('Notification created.'); await load(); } });
    await load();
  });
})();
