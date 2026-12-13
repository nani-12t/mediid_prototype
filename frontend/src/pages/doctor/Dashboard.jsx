import React from 'react';
import PatientDashboard from '../patient/Dashboard';
import { usePortal } from '../../context/PortalContext';

export default function DoctorDashboard() {
  const { patients, busy, run, reloadPatients } = usePortal();
  return <>
    <PatientDashboard />
    <section className="panel">
      <h3>Consultation access</h3>
      <p>{patients.length
        ? 'Showing patients who have activated sharing for a current consultation.'
        : 'No patient is currently sharing records. Ask the patient to activate sharing in their portal.'}</p>
      <button className="secondary" disabled={busy} onClick={() => run(reloadPatients)}>
        Refresh consultation access
      </button>
    </section>
  </>;
}
