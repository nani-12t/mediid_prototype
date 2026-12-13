import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function ConsultationSharing() {
  const { isDoctor, appointments, busy, run, post, refresh } = usePortal();
  if (isDoctor) return null;
  const eligible = appointments.filter(item => ['available', 'active'].includes(item.consultation_access));
  if (!eligible.length) return null;
  return <section className="panel">
    <h3>Consultation record sharing</h3>
    <p>Share records with the appointed doctor during a consultation. You can revoke access at any time.</p>
    {eligible.map(item => {
      const active = item.consultation_access === 'active';
      return <div className="list-row" key={item.id}>
        <strong>{item.doctor_name}</strong>
        <button className="secondary" disabled={busy} onClick={() => run(async () => {
          await post('/appointments/' + item.id + '/access' + (active ? '/revoke' : ''), {});
          await refresh();
        }, active ? 'Record access revoked.' : 'Records shared for this consultation.')}>
          {active ? 'Revoke record access' : 'Share records'}
        </button>
      </div>;
    })}
  </section>;
}
