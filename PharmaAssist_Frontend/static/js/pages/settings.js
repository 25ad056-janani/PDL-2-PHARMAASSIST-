(function () {
  'use strict';
  const { $, $$, html, render, run, loading, handleForm, toast, pref, setPref, me, cap } = UI;
  run(async () => {
    $('#pageSize').value = pref('pageSize', '10');
    handleForm($('#prefsForm'), async (v) => { setPref('pageSize', v.pageSize); toast('Preferences saved.'); });
    render($('#connection'), html`<dl class="facts"><dt>Data source</dt><dd>${Api.demo ? 'Sample data (standalone demo)' : 'PharmaAssist backend'}</dd><dt>Not yet in the backend</dt><dd>Formulary, stock in/out, single-dose log, OCR text extraction, password reset and change, profile editing</dd></dl>`);
    const user = await me();
    if (user.role !== 'admin') return;
    $('#userAdmin').classList.remove('d-none');
    loading($('#users'));
    async function load() {
      const { users } = await Api.users();
      render($('#users'), html`<div class="table-responsive"><table class="table"><thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead><tbody>${users.map((u) => html`<tr><td>${u.full_name}</td><td>${u.email}</td><td><select class="form-select form-select-sm w-auto" data-user="${u.id}" aria-label="Role for ${u.full_name}" ${UI.raw(u.id === user.id ? 'disabled' : '')}>${['admin', 'pharmacist', 'staff'].map((r) => html`<option value="${r}" ${UI.raw(r === u.role ? 'selected' : '')}>${cap(r)}</option>`)}</select></td></tr>`)}</tbody></table></div>`);
    }
    $('#users').onchange = (e) => run(async () => {
      try { await Api.setRole(Number(e.target.dataset.user), e.target.value); toast('Role updated.'); }
      catch (error) { toast(error.message, 'error'); }
      await load();
    });
    await load();
  });
})();
