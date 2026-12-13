import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function Prescriptions() {
  const { isDoctor, patientId, busy, run, post, refresh, prescriptions } = usePortal();
  return (<section className="panel">
    <h3>Prescriptions</h3>{isDoctor && patientId && <form className="history-form" onSubmit={event => { event.preventDefault(); const values = Object.fromEntries(new FormData(event.currentTarget)); run(async () => { await post(`/patients/${patientId}/prescriptions`, values); await refresh(); event.target.reset(); }, 'Prescription recorded.'); }}>
    <label>Medication<input name="medication" required minLength="2" maxLength="200" />
    </label>
    <label>Dosage<input name="dosage" required minLength="2" maxLength="200" />
    </label>
    <label>Instructions<textarea name="instructions" maxLength="1000" />
    </label>
    <button className="primary" disabled={busy}>Save prescription</button>
    </form>}{prescriptions.map(item => <div className="summary" key={item.id}>
    <strong>{item.medication} — {item.dosage}</strong>
    <p>{item.instructions}</p>
    <small>{new Date(item.issued_at).toLocaleDateString('en-IN')}</small>
    </div>)}{!prescriptions.length && <p className="empty">No prescriptions recorded.</p>}</section>);
}
