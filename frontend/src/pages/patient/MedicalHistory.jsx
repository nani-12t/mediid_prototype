import Prescriptions from '../../components/clinical/Prescriptions';
import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function MedicalHistory() {
  const { isDoctor, patientId, busy, run, post, refresh, encounters, prescriptions } = usePortal();

  return (<>
    <h2>Medical history</h2>
    <section className="panel">
    <h3>Clinical encounters</h3>{isDoctor && patientId && <form className="history-form" onSubmit={event => { event.preventDefault(); const values = Object.fromEntries(new FormData(event.currentTarget)); run(async () => { await post(`/patients/${patientId}/encounters`, values); await refresh(); event.target.reset(); }, 'Encounter recorded.'); }}>
    <label>Subjective<textarea name="subjective" maxLength="4000" />
    </label>
    <label>Objective<textarea name="objective" maxLength="4000" />
    </label>
    <label>Assessment<textarea name="assessment" maxLength="4000" />
    </label>
    <label>Plan<textarea name="plan" maxLength="4000" />
    </label>
    <button className="primary" disabled={busy}>Save encounter</button>
    </form>}{encounters.map(item => <div className="summary" key={item.id}>
    <strong>{new Date(item.occurred_at).toLocaleDateString('en-IN')}</strong>{[['Subjective', item.subjective], ['Objective', item.objective], ['Assessment', item.assessment], ['Plan', item.plan]].filter(([, value]) => value).map(([label, value]) => <p key={label}>
    <b>{label}:</b> {value}</p>)}</div>)}{!encounters.length && <p className="empty">No encounters recorded.</p>}</section>
    <Prescriptions />
    </>);
}
