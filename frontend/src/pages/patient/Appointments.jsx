import React from 'react';
import { CalendarDays } from 'lucide-react';
import { usePortal } from '../../context/PortalContext';
import ConsultationSharing from '../../components/clinical/ConsultationSharing';
import JoinConsultation from '../../components/clinical/JoinConsultation';
import AppointmentAssistant from '../../components/ai/AppointmentAssistant';

export default function Appointments() {
  const { isDoctor, appointments, busy, run, post, refresh } = usePortal();

  return <>
    {!isDoctor && <AppointmentAssistant />}
    <section className="panel">
      <h3>Schedule</h3>
      <button className="secondary" disabled={busy} onClick={() => run(refresh)}>Refresh schedule</button>
      {!appointments.length && <p className="empty">No appointments yet.</p>}
      {appointments.map(item => <div className="list-row" key={item.id}>
        <div className="row-icon"><CalendarDays size={18} /></div>
        <div>
          <strong>{isDoctor ? item.patient_name : item.doctor_name}</strong>
          <small>{new Date(item.starts_at).toLocaleString('en-IN', { dateStyle: 'full', timeStyle: 'short' })}</small>
          <small>{item.consultation_type === 'online' ? 'Online' : 'In-person'}{item.reason && ' - ' + item.reason}</small>
          <JoinConsultation appointment={item} />
        </div>
        <span className="pill">{item.status}</span>
        {item.status === 'booked' && new Date(item.starts_at) > new Date() &&
          <button className="secondary" disabled={busy} onClick={() => window.confirm('Cancel this appointment?') &&
            run(async () => { await post('/appointments/' + item.id + '/cancel', {}); await refresh(); }, 'Appointment cancelled.')
          }>Cancel</button>}
      </div>)}
    </section>
    <ConsultationSharing />
  </>;
}
