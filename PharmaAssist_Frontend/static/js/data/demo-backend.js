/* Demo mode only: answers the documented requests from sample data kept in sessionStorage.
   It exists so the frontend can be developed without the backend. Never used in live mode. */
(function () {
  'use strict';
  if (document.body.dataset.mode !== 'demo') return;
  const KEY = 'pharmaassist-demo-v1';
  let db;
  try { db = JSON.parse(sessionStorage.getItem(KEY)); } catch (_) { db = null; }
  db = db || Object.assign({ session: null }, structuredClone(window.SAMPLE.server));
  const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify(db)); } catch (_) { /* memory only */ } };

  const nextId = (rows) => rows.reduce((m, r) => Math.max(m, r.id), 0) + 1;
  const now = () => new Date().toISOString().slice(0, 19).replace('T', ' ');
  const ok = (data, status = 200) => ({ status, data });
  const fail = (status, error, fields) => ({ status, data: fields ? { error, fields } : { error } });
  const publicUser = ({ password, ...u }) => u;
  const log = (action, entity_type, entity_id) => db.activities.unshift({ id: nextId(db.activities), user_name: db.session ? user().full_name : null, action, entity_type, entity_id, created_at: now() });
  const user = () => db.users.find((u) => u.id === db.session);
  const medName = (id) => db.medicines.find((m) => m.id === id) || {};
  const rxFor = (pid) => db.prescriptions.filter((r) => r.patient_id === pid).map((r) => ({ ...r, medicine_name: medName(r.medicine_id).name || null, strength: medName(r.medicine_id).strength || null }));
  const adherenceFor = (pid) => db.adherence_records.filter((r) => !pid || r.patient_id === pid)
    .map((r) => ({ ...r, patient_name: (db.patients.find((p) => p.id === r.patient_id) || {}).full_name }));

  function crud(method, rows, id, body, one, many, unique) {
    if (method === 'GET' && !id) return ok({ [many]: rows, total: rows.length });
    const row = rows.find((r) => r.id === id);
    if (id && !row) return fail(404, 'Record not found.');
    if (method === 'GET') return ok({ [one]: row });
    if (method === 'DELETE') {
      if (user().role === 'staff') return fail(403, 'You do not have permission for this action.');
      if (one === 'medicine' && (db.prescriptions.some((r) => r.medicine_id === id) || db.inventory.some((r) => r.medicine_id === id)))
        return fail(409, 'The record conflicts with existing data (duplicate or still in use).');
      rows.splice(rows.indexOf(row), 1);
      if (one === 'patient') for (const k of ['prescriptions', 'adherence_records', 'reviews', 'prior_authorizations']) db[k] = db[k].filter((r) => r.patient_id !== id);
      log('deleted', one, id);
      return ok({ message: 'Deleted.' });
    }
    if (rows.some((r) => r.id !== id && unique({ ...row, ...body }) === unique(r))) return fail(409, 'A record with these details already exists.');
    const saved = row ? Object.assign(row, body, { updated_at: now() }) : { id: nextId(rows), ...body, created_at: now(), updated_at: now() };
    if (!row) rows.push(saved);
    log(row ? 'updated' : 'created', one, saved.id);
    return ok({ [one]: saved }, row ? 200 : 201);
  }

  function summary() {
    const today = window.SAMPLE.day(0), week = window.SAMPLE.day(7), soon = window.SAMPLE.day(90);
    const attention = new Set(db.reviews.filter((r) => r.status === 'pending').map((r) => r.patient_id));
    db.patients.forEach((p) => { const a = adherenceFor(p.id); const s = a.reduce((n, r) => n + r.scheduled_doses, 0);
      if (s && a.reduce((n, r) => n + r.taken_doses, 0) / s < 0.8) attention.add(p.id); });
    db.refills.filter((r) => !r.refilled_date && r.due_date < today).forEach((r) => { const rx = db.prescriptions.find((x) => x.id === r.prescription_id); if (rx) attention.add(rx.patient_id); });
    const stocked = db.inventory.filter((b) => b.quantity > 0);
    return { total_patients: db.patients.length, total_medicines: db.medicines.length,
      active_prescriptions: db.prescriptions.filter((r) => r.status === 'active').length,
      patients_requiring_attention: attention.size, pending_reviews: db.reviews.filter((r) => r.status === 'pending').length,
      upcoming_refills: db.refills.filter((r) => !r.refilled_date && r.due_date >= today && r.due_date <= week && db.prescriptions.some((x) => x.id === r.prescription_id && x.status === 'active')).length,
      expiring_medicines: new Set(stocked.filter((b) => b.expiry_date >= today && b.expiry_date <= soon).map((b) => b.medicine_id)).size,
      expired_batches: stocked.filter((b) => b.expiry_date < today).length };
  }

  function report(kind, pid) {
    const specs = {
      patients: ['Patient Report', ['patient_code', 'full_name', 'date_of_birth', 'gender', 'phone', 'email', 'allergies'], () => db.patients.filter((p) => !pid || p.id === pid)],
      medicines: ['Medicine Report', ['name', 'generic_name', 'strength', 'form', 'manufacturer', 'unit_price'], () => db.medicines],
      adherence: ['Adherence Report', ['patient_name', 'record_date', 'scheduled_doses', 'taken_doses'], () => adherenceFor(pid)],
      inventory: ['Inventory Report', ['medicine_name', 'strength', 'batch_number', 'quantity', 'reorder_level', 'expiry_date'], () => db.inventory.map((b) => ({ ...b, medicine_name: medName(b.medicine_id).name, strength: medName(b.medicine_id).strength }))],
    };
    if (!specs[kind]) return fail(404, 'Unknown report type.');
    const [title, columns, rows] = specs[kind];
    return ok({ title, columns, rows: rows().map((r) => Object.fromEntries(columns.map((c) => [c, r[c] ?? null]))) });
  }

  function route(method, url, body) {
    const u = new URL(url, location.origin), path = u.pathname.replace('/api/', ''), parts = path.split('/');
    const id = Number(parts[1]) || null;
    if (path === 'auth/csrf') return ok({ csrf_token: 'demo' });
    if (path === 'auth/register') {
      if (db.users.some((x) => x.email === body.email.toLowerCase())) return fail(409, 'An account with this email already exists.');
      const account = { id: nextId(db.users), full_name: body.full_name, email: body.email.toLowerCase(), password: body.password, role: 'staff', created_at: now() };
      db.users.push(account);
      return ok({ user: publicUser(account) }, 201);
    }
    if (path === 'auth/login') {
      const match = db.users.find((x) => x.email === body.email.toLowerCase() && x.password === body.password);
      if (!match) return fail(401, 'Invalid email or password.');
      db.session = match.id;
      log('logged in', 'user', match.id);
      return ok({ user: publicUser(match), csrf_token: 'demo' });
    }
    if (!user()) return fail(401, 'Login required.');
    if (path === 'auth/logout') { db.session = null; return ok({ message: 'Logged out.' }); }
    if (path === 'auth/me') return ok({ user: publicUser(user()) });
    if (parts[0] === 'users') {
      if (user().role !== 'admin') return fail(403, 'You do not have permission for this action.');
      if (!parts[1]) return ok({ users: db.users.map(publicUser) });
      if (id === db.session) return fail(400, 'You cannot change your own role.');
      const target = db.users.find((x) => x.id === id);
      target.role = body.role;
      return ok({ user: publicUser(target) });
    }
    if (parts[0] === 'patients' && parts[2]) {
      const patient = db.patients.find((p) => p.id === id);
      if (!patient) return fail(404, 'Patient not found.');
      if (parts[2] === 'profile') return ok({ patient, prescriptions: rxFor(id), adherence_records: adherenceFor(id),
        prior_authorizations: db.prior_authorizations.filter((r) => r.patient_id === id), reviews: db.reviews.filter((r) => r.patient_id === id) });
      if (parts[2] === 'medication-history') return ok({ history: rxFor(id).map((r) => ({ ...r, refills: db.refills.filter((f) => f.prescription_id === r.id) })) });
      const upload = parts[3] === 'upload';
      const rx = { id: nextId(db.prescriptions), patient_id: id, medicine_id: null, dosage: null, frequency: null, start_date: null, end_date: null,
        ...(upload ? { status: 'pending_ocr', upload_filename: 'demo-upload' } : { status: 'active', ...body }), created_at: now() };
      db.prescriptions.push(rx);
      log(upload ? 'uploaded' : 'created', 'prescription', rx.id);
      return ok({ prescription: rx }, 201);
    }
    if (parts[0] === 'patients') return crud(method, db.patients, id, body, 'patient', 'patients', (r) => String(r.patient_code));
    if (parts[0] === 'medicines') return crud(method, db.medicines, id, body, 'medicine', 'medicines', (r) => `${r.name}|${r.strength}|${r.form}`.toLowerCase());
    if (parts[0] === 'prescriptions') {
      const rx = db.prescriptions.find((r) => r.id === id);
      if (!rx) return fail(404, 'Prescription not found.');
      Object.assign(rx, body);
      log('updated', 'prescription', id);
      return ok({ prescription: rx });
    }
    if (path === 'dashboard/summary') return ok(summary());
    if (path === 'dashboard/activities') return ok({ activities: db.activities.slice(0, 20) });
    if (path === 'dashboard/adherence') {
      const by = {}; let s = 0, t = 0;
      db.adherence_records.forEach((r) => { const d = by[r.record_date] ||= [0, 0]; d[0] += r.taken_doses; d[1] += r.scheduled_doses; t += r.taken_doses; s += r.scheduled_doses; });
      const labels = Object.keys(by).sort();
      return ok({ overall_percent: s ? Math.round(1000 * t / s) / 10 : null, labels, values: labels.map((d) => Math.round(1000 * by[d][0] / by[d][1]) / 10) });
    }
    if (parts[0] === 'notifications') {
      const mine = db.notifications.filter((n) => n.user_id === db.session).sort((a, b) => b.id - a.id);
      const live = mine.filter((n) => !n.deleted_at);
      if (parts[1] === 'history') return ok({ notifications: mine });
      if (method === 'GET') return ok({ notifications: u.searchParams.get('unread') ? live.filter((n) => !n.read_at) : live, unread_count: live.filter((n) => !n.read_at).length });
      if (method === 'POST') {
        const note = { id: nextId(db.notifications), user_id: db.session, patient_id: null, read_at: null, deleted_at: null, created_at: now(), ...body };
        db.notifications.push(note);
        return ok({ notification: note }, 201);
      }
      const note = live.find((n) => n.id === id);
      if (!note) return fail(404, 'Notification not found.');
      if (method === 'DELETE') note.deleted_at = now(); else note.read_at = now();
      return ok(method === 'DELETE' ? { message: 'Notification deleted.' } : { notification: note });
    }
    if (parts[0] === 'reports') return report(parts[1], Number(u.searchParams.get('patient_id')) || null);
    return fail(404, 'Unknown endpoint.');
  }

  window.DemoBackend = {
    async handle(method, url, body) {
      await new Promise((r) => setTimeout(r, 80));
      const result = route(method, url, body instanceof FormData ? {} : body);
      save();
      return structuredClone(result);
    },
  };
})();
