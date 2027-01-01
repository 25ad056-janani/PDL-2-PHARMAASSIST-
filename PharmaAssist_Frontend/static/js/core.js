/* Shared UI helpers: safe HTML, toasts, loading states, forms, modals, tables, charts, app shell. */
(function () {
  'use strict';
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const BASE = document.body.dataset.base;

  /* html`` escapes every value unless it came from html`` or raw(). */
  class Safe { constructor(v) { this.value = v; } toString() { return this.value; } }
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const part = (v) => Array.isArray(v) ? v.map(part).join('') : v instanceof Safe ? v.value : esc(v);
  const html = (s, ...v) => new Safe(s.reduce((out, str, i) => out + str + (i < v.length ? part(v[i]) : ''), ''));
  const raw = (v) => new Safe(v);
  const render = (el, content) => { el.innerHTML = part(content); };

  const today = () => window.SAMPLE.day(0);
  const daysUntil = (date) => Math.round((Date.parse(date) - Date.parse(today())) / 86400000);
  const fmtDate = (v) => v ? new Date(v + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';
  const fmtTime = (v) => v ? new Date(v.replace(' ', 'T') + 'Z').toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—';
  const money = (v) => '₹' + Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const age = (dob) => { const d = new Date(dob), n = new Date(); return n.getFullYear() - d.getFullYear() - (n < new Date(n.getFullYear(), d.getMonth(), d.getDate()) ? 1 : 0); };
  const cap = (s) => String(s || '').replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
  const pill = (text, tone = '', icon = '') => html`<span class="pill ${tone}">${icon ? html`<i class="bi bi-${icon}"></i>` : ''}${text}</span>`;
  const sampleTag = (why) => html`<span class="sample-tag" title="${why}"><i class="bi bi-flask"></i>Sample data</span>`;

  function toast(message, type = 'success') {
    const el = document.createElement('div');
    el.className = `toast text-bg-${type === 'error' ? 'danger' : type} border-0`;
    el.setAttribute('role', type === 'error' ? 'alert' : 'status');
    render(el, html`<div class="d-flex"><div class="toast-body">${message}</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>`);
    $('#toasts').append(el);
    el.addEventListener('hidden.bs.toast', () => el.remove());
    new bootstrap.Toast(el, { delay: 4000 }).show();
  }

  const loading = (el, label = 'Loading…') => render(el, html`<div class="empty" role="status"><span class="spinner-border spinner-border-sm me-2"></span>${label}</div>`);

  function showError(error) {
    render($('#pageAlert'), html`<div class="alert alert-danger d-flex justify-content-between align-items-center gap-2" role="alert"><span><i class="bi bi-exclamation-triangle me-2"></i>${error.message || 'Something went wrong.'}</span><button class="btn btn-sm btn-outline-danger" type="button" data-reload>Try again</button></div>`);
    $('[data-reload]').onclick = () => location.reload();
    $$('#main .spinner-border').forEach((s) => { s.parentElement.textContent = 'Not loaded.'; });
    if (!(error instanceof window.ApiError)) console.error(error);
  }
  const run = (fn) => Promise.resolve().then(fn).catch(showError);

  async function busy(button, fn) {
    const before = button.innerHTML;
    button.disabled = true;
    render(button, html`<span class="spinner-border spinner-border-sm me-1"></span>Please wait`);
    try { return await fn(); } finally { button.disabled = false; button.innerHTML = before; }
  }

  function markInvalid(input, message) {
    input.classList.add('is-invalid');
    input.setAttribute('aria-invalid', 'true');
    let note = input.closest('.field')?.querySelector('.invalid-feedback');
    if (!note) { note = document.createElement('div'); note.className = 'invalid-feedback'; (input.closest('.field') || input.parentElement).append(note); }
    note.textContent = message;
    note.style.display = 'block';
  }
  function clearInvalid(form) {
    $$('.is-invalid', form).forEach((i) => { i.classList.remove('is-invalid'); i.removeAttribute('aria-invalid'); });
    $$('.invalid-feedback', form).forEach((n) => n.remove());
    $$('.form-error', form).forEach((n) => n.remove());
  }
  function validate(form, custom) {
    clearInvalid(form);
    const errors = {};
    $$('input,select,textarea', form).forEach((i) => {
      if (!i.name) return;
      if (i.required && i.type !== 'checkbox' && i.type !== 'file' && !i.value.trim()) errors[i.name] = 'This field is required.';
      else if (!i.validity.valid) errors[i.name] = i.validity.valueMissing ? 'This field is required.' : i.dataset.message || i.validationMessage;
    });
    Object.assign(errors, custom ? custom(Object.fromEntries(new FormData(form))) : {});
    Object.entries(errors).forEach(([name, message]) => form.elements[name] && markInvalid(form.elements[name], message));
    $('.is-invalid', form)?.focus();
    return Object.keys(errors).length === 0;
  }
  /* Validate, submit, and show server field errors next to their inputs. */
  function handleForm(form, submit, custom) {
    form.noValidate = true;
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!validate(form, custom)) return;
      const values = Object.fromEntries([...new FormData(form)].map(([k, v]) => [k, typeof v === 'string' && !/password/.test(k) ? v.trim() : v]));
      try { await busy(event.submitter || $('[type=submit]', form), () => submit(values)); }
      catch (error) {
        Object.entries(error.fields || {}).forEach(([n, m]) => form.elements[n] && markInvalid(form.elements[n], `${cap(n)} ${m}.`));
        const note = document.createElement('div');
        note.className = 'alert alert-danger form-error py-2';
        note.setAttribute('role', 'alert');
        note.textContent = error.message || 'Could not save.';
        form.querySelector('.modal-body')?.prepend(note) || form.prepend(note);
        if (!(error instanceof window.ApiError)) console.error(error);
      }
    });
  }

  /* fields: {name,label,type,options:[[value,label]],required,value,max,pattern,min,step,help,full,message} */
  function field(f, i) {
    const id = `f-${f.name}-${i}`, value = f.value ?? '';
    const attrs = raw(['required', 'maxlength', 'pattern', 'min', 'max', 'step'].map((a) => f[a] === undefined || f[a] === false ? '' : ` ${a}="${esc(f[a] === true ? a : f[a])}"`).join('') + (f.message ? ` data-message="${esc(f.message)}"` : ''));
    const control = f.type === 'select'
      ? html`<select class="form-select" id="${id}" name="${f.name}"${attrs}>${f.options.map(([v, l]) => html`<option value="${v}" ${raw(String(v) === String(value) ? 'selected' : '')}>${l}</option>`)}</select>`
      : f.type === 'textarea' ? html`<textarea class="form-control" id="${id}" name="${f.name}" rows="3"${attrs}>${value}</textarea>`
      : html`<input class="form-control" id="${id}" name="${f.name}" type="${f.type || 'text'}" value="${value}"${attrs}>`;
    return html`<div class="field ${f.full ? 'col-12' : 'col-sm-6'}"><label class="form-label" for="${id}">${f.label}${f.required ? html` <span class="text-danger">*</span>` : ''}</label>${control}${f.help ? html`<div class="form-text">${f.help}</div>` : ''}</div>`;
  }

  function formModal({ title, fields, submitLabel = 'Save', onSubmit, check, note }) {
    const el = document.createElement('div');
    el.className = 'modal fade';
    el.tabIndex = -1;
    render(el, html`<div class="modal-dialog modal-lg modal-dialog-scrollable"><form class="modal-content">
      <div class="modal-header"><h2 class="modal-title fs-5">${title}</h2><button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button></div>
      <div class="modal-body">${note ? html`<p class="text-secondary">${note}</p>` : ''}<div class="row g-3">${fields.map(field)}</div></div>
      <div class="modal-footer"><button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button><button type="submit" class="btn btn-primary">${submitLabel}</button></div></form></div>`);
    document.body.append(el);
    const modal = new bootstrap.Modal(el);
    const form = $('form', el);
    handleForm(form, async (values) => { await onSubmit(values); modal.hide(); }, check);
    el.addEventListener('hidden.bs.modal', () => { modal.dispose(); el.remove(); });
    modal.show();
  }

  function confirmAction({ title, message, label = 'Delete', onConfirm }) {
    formModal({ title, note: message, fields: [], submitLabel: label, onSubmit: onConfirm });
  }

  /* Searchable, filterable, sortable, paged table.
     columns: {label, value(row) -> sortable, cell(row) -> html}. filters: {label, value(row), options?} */
  function dataTable(el, { columns, rows, filters = [], search = true, empty = 'No records found.', query = '' }) {
    const size = Number(pref('pageSize', 10));
    const state = { rows, q: query, page: 0, sort: null, dir: 1, picked: {} };
    render(el, html`<div class="toolbar">${search ? html`<input type="search" class="form-control" placeholder="Search this list" aria-label="Search this list" value="${query}">` : ''}
      ${filters.map((f, i) => html`<select class="form-select" data-filter="${i}" aria-label="${f.label}"></select>`)}</div>
      <div class="table-responsive"><table class="table table-hover"><thead><tr>${columns.map((c, i) => html`<th scope="col">${c.value ? html`<button type="button" data-sort="${i}">${c.label} <i class="bi bi-arrow-down-up"></i></button>` : c.label}</th>`)}</tr></thead><tbody></tbody></table></div>
      <div class="pager"><span></span><div class="btn-group"><button type="button" class="btn btn-sm btn-outline-secondary" data-prev>Previous</button><button type="button" class="btn btn-sm btn-outline-secondary" data-next>Next</button></div></div>`);
    function options() {
      filters.forEach((f, i) => {
        const select = $(`[data-filter="${i}"]`, el);
        const list = f.options || [...new Set(state.rows.map(f.value).filter(Boolean))].sort();
        render(select, html`<option value="">${f.label}: all</option>${list.map((v) => html`<option value="${v}">${cap(v)}</option>`)}`);
        select.value = state.picked[i] || '';
      });
    }
    function draw() {
      const q = state.q.toLowerCase();
      let list = state.rows.filter((r) => (!q || columns.some((c) => c.value && String(c.value(r) ?? '').toLowerCase().includes(q)))
        && filters.every((f, i) => !state.picked[i] || String(f.value(r)) === state.picked[i]));
      if (state.sort !== null) { const v = columns[state.sort].value; list = [...list].sort((a, b) => state.dir * String(v(a) ?? '').localeCompare(String(v(b) ?? ''), 'en', { numeric: true })); }
      const pages = Math.max(1, Math.ceil(list.length / size));
      state.page = Math.min(state.page, pages - 1);
      render($('tbody', el), list.length ? list.slice(state.page * size, (state.page + 1) * size).map((r) => html`<tr data-id="${r.id ?? ''}">${columns.map((c) => html`<td>${c.cell ? c.cell(r) : c.value(r) ?? '—'}</td>`)}</tr>`)
        : html`<tr><td colspan="${columns.length}" class="empty">${empty}</td></tr>`);
      $('.pager span', el).textContent = `${list.length} record${list.length === 1 ? '' : 's'} · page ${state.page + 1} of ${pages}`;
      $('[data-prev]', el).disabled = state.page === 0;
      $('[data-next]', el).disabled = state.page >= pages - 1;
    }
    $('input[type=search]', el)?.addEventListener('input', (e) => { state.q = e.target.value; state.page = 0; draw(); });
    $$('[data-filter]', el).forEach((s) => s.addEventListener('change', () => { state.picked[s.dataset.filter] = s.value; state.page = 0; draw(); }));
    $$('[data-sort]', el).forEach((b) => b.addEventListener('click', () => { const i = Number(b.dataset.sort); state.dir = state.sort === i ? -state.dir : 1; state.sort = i; draw(); }));
    $('[data-prev]', el).onclick = () => { state.page--; draw(); };
    $('[data-next]', el).onclick = () => { state.page++; draw(); };
    options(); draw();
    return { update(next) { state.rows = next; options(); draw(); }, rowOf: (node) => state.rows.find((r) => String(r.id) === node.closest('tr').dataset.id) };
  }

  const COLORS = { blue: '#2a78d6', aqua: '#1baf7a', yellow: '#eda100', good: '#0ca30c', warn: '#fab219', bad: '#d03b3b' };
  const charts = new Map();
  function chart(canvas, type, labels, datasets, { suffix = '', max, horizontal = false, stacked = false } = {}) {
    charts.get(canvas)?.destroy();
    const round = type === 'doughnut';
    const value = { beginAtZero: true, max, stacked, grid: { color: '#e3e9f0' }, ticks: { callback: (v) => v + suffix } };
    const category = { stacked, grid: { display: false }, ticks: { maxTicksLimit: type === 'line' ? 8 : undefined, maxRotation: 0 } };
    charts.set(canvas, new Chart(canvas, { type,
      data: { labels, datasets: datasets.map((d) => ({ borderWidth: 2, ...(type === 'line' ? { tension: .25, pointRadius: 2, pointHoverRadius: 5, borderColor: d.color, backgroundColor: d.color }
        : { backgroundColor: d.colors || d.color, borderColor: '#fff', borderWidth: round ? 2 : 1, borderRadius: round ? 0 : 4, maxBarThickness: 28 }), ...d })) },
      options: { responsive: true, maintainAspectRatio: false, animation: false, indexAxis: horizontal ? 'y' : 'x', interaction: { mode: round ? 'nearest' : 'index', intersect: round },
        plugins: { legend: { display: round || datasets.length > 1, position: 'bottom' }, tooltip: { callbacks: { label: (c) => ` ${round ? c.label : c.dataset.label}: ${round ? c.parsed : horizontal ? c.parsed.x : c.parsed.y}${suffix}` } } },
        scales: round ? {} : horizontal ? { x: value, y: category } : { x: category, y: value } } }));
  }

  function pref(key, fallback) { try { return localStorage.getItem('pa-' + key) ?? fallback; } catch (_) { return fallback; } }
  function setPref(key, value) { try { localStorage.setItem('pa-' + key, value); } catch (_) { /* storage blocked */ } }

  /* Changes to features without an endpoint are kept in this browser tab only. */
  const local = {
    get(key, fallback) { try { return JSON.parse(sessionStorage.getItem('pa-local-' + key)) ?? structuredClone(fallback); } catch (_) { return structuredClone(fallback); } },
    set(key, value) { try { sessionStorage.setItem('pa-local-' + key, JSON.stringify(value)); } catch (_) { /* storage blocked */ } },
  };

  function downloadCsv(name, columns, rows) {
    const cell = (v) => { let s = String(v ?? ''); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return `"${s.replace(/"/g, '""')}"`; };
    const text = '\ufeff' + [columns, ...rows.map((r) => columns.map((c) => r[c]))].map((r) => r.map(cell).join(',')).join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'text/csv' }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  let mePromise;
  const me = () => (mePromise ||= window.Api.me().then((d) => d.user));
  async function refreshUnread() {
    const badge = $('#unreadBadge');
    if (!badge) return;
    const { unread_count: n } = await window.Api.unread();
    badge.textContent = n > 99 ? '99+' : n;
    badge.classList.toggle('d-none', !n);
  }

  window.UI = { $, $$, BASE, html, raw, render, today, daysUntil, fmtDate, fmtTime, money, age, cap, pill, sampleTag, toast, loading, showError, run, busy, validate, handleForm, formModal, confirmAction, dataTable, chart, COLORS, pref, setPref, local, downloadCsv, me, refreshUnread };

  /* Never let a form reload the page before its script is ready. */
  document.addEventListener('submit', (e) => { if (!e.target.classList.contains('top-search')) e.preventDefault(); });

  /* App shell on signed-in pages */
  if ($('#logoutButton')) {
    run(async () => {
      const user = await me();
      $('#userName').textContent = user.full_name;
      $('#userInitials').textContent = user.full_name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();
      await refreshUnread();
    });
    $('#logoutButton').onclick = () => confirmAction({ title: 'Sign out', message: 'End your session on this device?', label: 'Sign out',
      onConfirm: async () => { await window.Api.logout(); location.assign(BASE + '/login?signedout=1'); } });
  }
})();
