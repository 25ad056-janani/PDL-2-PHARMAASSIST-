/* Field definitions shared by list and detail pages. Limits match the backend's validation. */
(function () {
  'use strict';
  const { formModal, toast, today } = UI;
  const clean = (values, numbers) => Object.fromEntries(Object.entries(values).map(([k, v]) => [k, v === '' ? null : numbers.includes(k) ? Number(v) : v]));

  window.Forms = {
    patient(patient, done) {
      const p = patient || {};
      formModal({
        title: patient ? 'Edit patient' : 'Add patient',
        fields: [
          { name: 'patient_code', label: 'Patient code', required: true, maxlength: 20, value: p.patient_code },
          { name: 'full_name', label: 'Full name', required: true, maxlength: 100, value: p.full_name },
          { name: 'date_of_birth', label: 'Date of birth', type: 'date', required: true, min: '1900-01-01', max: today(), value: p.date_of_birth, message: 'Choose a date from 1900 up to today.' },
          { name: 'gender', label: 'Gender', type: 'select', required: true, value: p.gender, options: [['', 'Choose…'], ['female', 'Female'], ['male', 'Male'], ['other', 'Other']] },
          { name: 'phone', label: 'Phone', type: 'tel', maxlength: 20, pattern: '[0-9+() \\-]{6,20}', value: p.phone, message: 'Use 6 to 20 digits, spaces, + or -.' },
          { name: 'email', label: 'Email', type: 'email', maxlength: 254, value: p.email },
          { name: 'formulary_plan_id', label: 'Formulary plan number', type: 'number', min: 1, step: 1, value: p.formulary_plan_id },
          { name: 'allergies', label: 'Allergies', type: 'textarea', maxlength: 500, full: true, value: p.allergies },
        ],
        async onSubmit(v) {
          const body = clean(v, ['formulary_plan_id']);
          await (patient ? Api.editPatient(patient.id, body) : Api.addPatient(body));
          toast(patient ? 'Patient updated.' : 'Patient added.');
          await done();
        },
      });
    },
    medicine(medicine, done) {
      const m = medicine || {};
      formModal({
        title: medicine ? 'Edit medicine' : 'Add medicine',
        fields: [
          { name: 'name', label: 'Brand name', required: true, maxlength: 100, value: m.name },
          { name: 'generic_name', label: 'Generic name', required: true, maxlength: 100, value: m.generic_name },
          { name: 'strength', label: 'Strength', required: true, maxlength: 50, value: m.strength },
          { name: 'form', label: 'Form', required: true, maxlength: 50, value: m.form, help: 'For example tablet, capsule or inhaler.' },
          { name: 'manufacturer', label: 'Manufacturer', maxlength: 100, value: m.manufacturer },
          { name: 'unit_price', label: 'Unit price (₹)', type: 'number', min: 0, max: 10000000, step: 0.01, value: m.unit_price },
        ],
        async onSubmit(v) {
          const body = clean(v, ['unit_price']);
          await (medicine ? Api.editMedicine(medicine.id, body) : Api.addMedicine(body));
          toast(medicine ? 'Medicine updated.' : 'Medicine added.');
          await done();
        },
      });
    },
    prescription(patientId, rx, medicines, done) {
      const r = rx || {};
      formModal({
        title: rx ? 'Edit prescription' : 'Add prescription',
        fields: [
          { name: 'medicine_id', label: 'Medicine', type: 'select', required: true, value: r.medicine_id, options: [['', 'Choose…'], ...medicines.map((m) => [m.id, `${m.name} ${m.strength}`])] },
          { name: 'status', label: 'Status', type: 'select', required: true, value: r.status || 'active', options: [['active', 'Active'], ['completed', 'Completed'], ['cancelled', 'Cancelled'], ['pending_ocr', 'Pending verification']] },
          { name: 'dosage', label: 'Dosage', maxlength: 100, value: r.dosage },
          { name: 'frequency', label: 'Frequency', maxlength: 100, value: r.frequency },
          { name: 'start_date', label: 'Start date', type: 'date', value: r.start_date },
          { name: 'end_date', label: 'End date', type: 'date', value: r.end_date },
        ],
        check: (v) => v.start_date && v.end_date && v.end_date < v.start_date ? { end_date: 'End date cannot be before the start date.' } : {},
        async onSubmit(v) {
          const body = clean(v, ['medicine_id']);
          await (rx ? Api.editPrescription(rx.id, body) : Api.addPrescription(patientId, body));
          toast('Prescription saved.');
          await done();
        },
      });
    },
  };
})();
