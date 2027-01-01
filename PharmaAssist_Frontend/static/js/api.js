/* Client for the endpoints in BACKEND_API_DOCUMENTATION.md, and nothing else.
   In demo mode the same requests are answered by data/demo-backend.js. */
(function () {
  'use strict';
  const DEMO = document.body.dataset.mode === 'demo';
  const BASE = document.body.dataset.base;
  let csrf = null;

  class ApiError extends Error {
    constructor(message, status, fields) { super(message); this.status = status; this.fields = fields || {}; }
  }

  async function send(method, path, body) {
    if (DEMO) return window.DemoBackend.handle(method, path, body);
    const options = { method, credentials: 'same-origin', headers: {} };
    if (method !== 'GET') {
      if (!csrf) csrf = (await send('GET', '/api/auth/csrf')).data.csrf_token;
      options.headers['X-CSRFToken'] = csrf;
    }
    if (body instanceof FormData) options.body = body;
    else if (body) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
    let response;
    try { response = await fetch(path, options); }
    catch (_) { throw new ApiError('Cannot reach the server. Check that the backend is running.', 0); }
    const data = await response.json().catch(() => ({}));
    return { status: response.status, data };
  }

  async function request(method, path, body, retried) {
    const { status, data } = await send(method, path, body);
    if (status < 400) {
      if (data.csrf_token) csrf = data.csrf_token;   // the token changes at login
      return data;
    }
    if (status === 400 && /CSRF/.test(data.error || '') && !retried) {
      csrf = null;
      return request(method, path, body, true);
    }
    const onAuthPage = ['login', 'register', 'forgot_password'].includes(document.body.dataset.page);
    if (status === 401 && !onAuthPage) location.assign(BASE + '/login?expired=1');
    throw new ApiError(data.error || `Request failed (${status}).`, status, data.fields);
  }

  async function listAll(path, key) {
    const rows = [];
    for (let offset = 0; ; offset += 200) {
      const data = await request('GET', `${path}?limit=200&offset=${offset}`);
      rows.push(...data[key]);
      if (data[key].length < 200) return rows;
    }
  }

  const get = (p) => request('GET', p);
  const post = (p, b) => request('POST', p, b);
  const patch = (p, b) => request('PATCH', p, b);
  const del = (p) => request('DELETE', p);

  window.ApiError = ApiError;
  window.Api = {
    demo: DEMO,
    register: (b) => post('/api/auth/register', b),
    login: (b) => post('/api/auth/login', b),
    logout: () => post('/api/auth/logout'),
    me: () => get('/api/auth/me'),
    users: () => get('/api/users'),
    setRole: (id, role) => patch(`/api/users/${id}/role`, { role }),
    patients: () => listAll('/api/patients', 'patients'),
    addPatient: (b) => post('/api/patients', b),
    editPatient: (id, b) => patch(`/api/patients/${id}`, b),
    deletePatient: (id) => del(`/api/patients/${id}`),
    patientProfile: (id) => get(`/api/patients/${id}/profile`),
    medicationHistory: (id) => get(`/api/patients/${id}/medication-history`),
    addPrescription: (patientId, b) => post(`/api/patients/${patientId}/prescriptions`, b),
    editPrescription: (id, b) => patch(`/api/prescriptions/${id}`, b),
    uploadPrescription: (patientId, form) => post(`/api/patients/${patientId}/prescriptions/upload`, form),
    prescriptionFileUrl: (id) => `/api/prescriptions/${id}/file`,
    medicines: () => listAll('/api/medicines', 'medicines'),
    medicine: (id) => get(`/api/medicines/${id}`),
    addMedicine: (b) => post('/api/medicines', b),
    editMedicine: (id, b) => patch(`/api/medicines/${id}`, b),
    deleteMedicine: (id) => del(`/api/medicines/${id}`),
    summary: () => get('/api/dashboard/summary'),
    adherence: () => get('/api/dashboard/adherence'),
    activities: () => get('/api/dashboard/activities'),
    notifications: () => get('/api/notifications?limit=200'),
    unread: () => get('/api/notifications?unread=1&limit=1'),
    notificationHistory: () => get('/api/notifications/history?limit=200'),
    addNotification: (b) => post('/api/notifications', b),
    readNotification: (id) => patch(`/api/notifications/${id}/read`),
    deleteNotification: (id) => del(`/api/notifications/${id}`),
    report: (kind, patientId) => get(`/api/reports/${kind}?format=json` + (patientId ? `&patient_id=${patientId}` : '')),
    reportUrl: (kind, format, patientId) => `/api/reports/${kind}?format=${format}` + (patientId ? `&patient_id=${patientId}` : ''),
  };
})();
