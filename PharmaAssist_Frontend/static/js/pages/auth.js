(function () {
  'use strict';
  const { $, $$, BASE, handleForm, render, html, toast } = UI;
  const query = new URLSearchParams(location.search);
  const notice = query.has('registered') ? 'Account created. Sign in to continue.' : query.has('signedout') ? 'You have signed out.' : query.has('expired') ? 'Please sign in to continue.' : '';
  if (notice) render($('#pageAlert'), html`<div class="alert alert-success" role="status">${notice}</div>`);

  $$('[data-toggle]').forEach((button) => button.addEventListener('click', () => {
    const input = document.getElementById(button.dataset.toggle);
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    button.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
    button.firstElementChild.className = show ? 'bi bi-eye-slash' : 'bi bi-eye';
  }));

  if ($('#loginForm')) handleForm($('#loginForm'), async (v) => { await Api.login(v); location.assign(BASE + '/'); });

  if ($('#registerForm')) handleForm($('#registerForm'), async ({ confirm, ...v }) => {
    await Api.register(v);
    location.assign(BASE + '/login?registered=1');
  }, (v) => {
    const errors = {};
    if (v.password && !(v.password.length >= 8 && /\p{L}/u.test(v.password) && /\d/.test(v.password))) errors.password = 'Use at least 8 characters with a letter and a number.';
    if (v.confirm && v.confirm !== v.password) errors.confirm = 'Passwords do not match.';
    return errors;
  });

  if ($('#forgotForm')) {
    handleForm($('#forgotForm'), async (v) => {
      $('#requestText').value = `Please reset the PharmaAssist password for ${v.email}.`;
      $('#request').classList.remove('d-none');
    });
    $('#copy').onclick = async () => {
      try { await navigator.clipboard.writeText($('#requestText').value); toast('Request copied.'); }
      catch (_) { $('#requestText').select(); toast('Press Ctrl+C to copy the selected text.', 'info'); }
    };
  }
})();
