/* TEMPORARY SAMPLE DATA. Entirely fictional.
   `server` stands in for the backend database in demo mode only.
   `extras` covers features the backend has no endpoint for yet; the UI tags those "Sample data". */
(function () {
  'use strict';
  const day = (n) => { const d = new Date(); d.setDate(d.getDate() + n);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  const stamp = (n) => `${day(n)} 09:30:00`;

  const patients = [
    ['Asha Demo', '1980-04-12', 'female', 'Penicillin'], ['Ravi Sample', '1967-11-03', 'male', ''],
    ['Meena Example', '1955-07-22', 'female', 'Sulfa drugs'], ['Karthik Test', '1992-01-15', 'male', ''],
    ['Divya Mock', '1988-09-30', 'female', ''], ['Suresh Placeholder', '1949-03-08', 'male', 'Aspirin'],
  ].map(([full_name, date_of_birth, gender, allergies], i) => ({ id: i + 1, patient_code: `PA-000${i + 1}`,
    full_name, date_of_birth, gender, allergies, phone: '', email: '', formulary_plan_id: 1, created_at: stamp(-90), updated_at: stamp(-90) }));

  const medicines = [
    ['DemoMet', 'Metformin', '500 mg', 'tablet', 'Fictional Labs', 2.5], ['DemoStat', 'Atorvastatin', '10 mg', 'tablet', 'Fictional Labs', 6],
    ['DemoPril', 'Enalapril', '5 mg', 'tablet', 'Sample Pharma', 3.2], ['DemoLo', 'Amlodipine', '5 mg', 'tablet', 'Sample Pharma', 2.1],
    ['DemoMox', 'Amoxicillin', '250 mg', 'capsule', 'Example Biotech', 4.8], ['DemoSol', 'Salbutamol', '100 mcg', 'inhaler', 'Example Biotech', 145],
  ].map(([name, generic_name, strength, form, manufacturer, unit_price], i) => ({ id: i + 1, name, generic_name, strength, form, manufacturer, unit_price, created_at: stamp(-90), updated_at: stamp(-90) }));

  const prescriptions = [[1, 1, 'twice daily'], [2, 2, 'once daily'], [3, 3, 'once daily'], [4, 5, 'three times daily'], [5, 6, 'as needed'], [6, 4, 'once daily']]
    .map(([patient_id, medicine_id, frequency], i) => ({ id: i + 1, patient_id, medicine_id, dosage: '1 unit', frequency, start_date: day(-60), end_date: null, status: 'active', upload_filename: null, ocr_text: null, created_at: stamp(-60) }));

  const rate = [0.97, 0.7, 0.93, 0.86, 0.95, 0.62];
  const adherence_records = [];
  prescriptions.forEach((rx, p) => {
    for (let n = 29; n >= 1; n--) {
      const scheduled = [2, 1, 1, 3, 2, 1][p];
      let taken = 0;
      for (let k = 0; k < scheduled; k++) taken += ((n * 37 + k * 17 + p * 11) % 100) < rate[p] * 100 ? 1 : 0;
      adherence_records.push({ id: adherence_records.length + 1, patient_id: rx.patient_id, prescription_id: rx.id, record_date: day(-n), scheduled_doses: scheduled, taken_doses: taken });
    }
  });

  window.SAMPLE = {
    day,
    server: {
      users: [{ id: 1, full_name: 'Demo Admin', email: 'demo@pharmaassist.test', password: 'Demo1234', role: 'admin', created_at: stamp(-120) },
              { id: 2, full_name: 'Demo Staff', email: 'staff@pharmaassist.test', password: 'Demo1234', role: 'staff', created_at: stamp(-100) }],
      patients, medicines, prescriptions, adherence_records,
      refills: [[1, -2, 60], [2, 3, 30], [3, 6, 30], [4, 12, 21], [6, 25, 30]].map(([prescription_id, due, quantity], i) => ({ id: i + 1, prescription_id, due_date: day(due), quantity, refilled_date: null })),
      inventory: [[1, 'DEMO-A1', 200, 40, 365], [2, 'DEMO-B1', 8, 10, 45], [3, 'DEMO-C1', 120, 30, 200], [4, 'DEMO-D1', 15, 25, 300], [5, 'DEMO-E1', 60, 20, -10], [6, 'DEMO-F1', 34, 5, 70]]
        .map(([medicine_id, batch_number, quantity, reorder_level, exp]) => ({ medicine_id, batch_number, quantity, reorder_level, expiry_date: day(exp) })),
      prior_authorizations: [{ id: 1, patient_id: 5, medicine_id: 6, plan_id: 1, status: 'pending', notes: 'Sample request', requested_at: stamp(-3), decided_at: null }],
      reviews: [{ id: 1, patient_id: 2, prescription_id: 2, status: 'pending', notes: 'Check missed doses', created_at: stamp(-2) }],
      notifications: [['refill', 'Refill overdue', 'Asha Demo has a refill past its due date.', 1], ['expiry', 'Batch expired', 'Batch DEMO-E1 has expired.', null], ['adherence', 'Low adherence', 'Suresh Placeholder is below 80% this month.', 6]]
        .map(([category, title, message, patient_id], i) => ({ id: i + 1, user_id: 1, category, title, message, patient_id, read_at: null, deleted_at: null, created_at: stamp(-i) })),
      activities: [{ id: 1, user_name: 'Demo Admin', action: 'created', entity_type: 'patient', entity_id: 6, created_at: stamp(-1) },
                   { id: 2, user_name: 'Demo Staff', action: 'updated', entity_type: 'medicine', entity_id: 2, created_at: stamp(-2) }],
    },
    extras: {
      plans: [{ id: 1, name: 'Sample Basic Plan', provider: 'Fictional Health Co' }, { id: 2, name: 'Sample Plus Plan', provider: 'Example Assurance' }],
      coverage: [ // plan, generic, brand, tier, copay, prior authorisation
        [1, 'Metformin', 'DemoMet', 1, 20, false], [1, 'Atorvastatin', 'DemoStat', 2, 50, false], [1, 'Enalapril', 'DemoPril', 1, 25, false],
        [1, 'Amlodipine', 'DemoLo', 1, 15, false], [1, 'Salbutamol', 'DemoSol', 3, 90, true],
        [2, 'Metformin', 'DemoMet', 1, 10, false], [2, 'Atorvastatin', 'DemoStat', 1, 30, false], [2, 'Amoxicillin', 'DemoMox', 2, 35, false], [2, 'Salbutamol', 'DemoSol', 2, 60, false],
      ].map(([plan_id, generic_name, brand, tier, copay, prior_auth]) => ({ plan_id, generic_name, brand, tier, copay, prior_auth })),
      doses: [['Asha Demo', 'DemoMet', '08:00', 'taken'], ['Asha Demo', 'DemoMet', '20:00', 'delayed'], ['Ravi Sample', 'DemoStat', '21:00', 'missed'], ['Meena Example', 'DemoPril', '09:00', 'taken']]
        .map(([patient, medicine, time, status], i) => ({ id: i + 1, date: day(-1), patient, medicine, time, status })),
      ocr: { text: 'Rx  DemoMet 500 mg tab\n1 tab twice daily x 30 days', medicine: 'DemoMet', dosage: '1 tablet', frequency: 'twice daily', days: 30 },
    },
  };
})();
