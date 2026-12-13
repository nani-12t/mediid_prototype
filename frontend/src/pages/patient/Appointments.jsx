import React from 'react';
import { usePortal } from '../../context/PortalContext';
import { CalendarDays } from 'lucide-react';
import ConsultationSharing from '../../components/clinical/ConsultationSharing';
import AppointmentAssistant from '../../components/ai/AppointmentAssistant';
export default function Appointments() {
  const { isDoctor, appointments, busy, run, post, refresh } = usePortal();

  return (<>
    <div className="section-heading">
    <div>
    <h2>Appointments</h2>
    <p>{isDoctor ? 'Your scheduled consultations.' : 'Find a consultation time in natural language, then confirm a suggested slot.'}</p>
    </div>
    </div>{!isDoctor && <AppointmentAssistant />}<section className="panel">
    <h3>Schedule</h3>{appointments.map(item => <div className="list-row" key={item.id}>
    <div className="row-icon">
    <CalendarDays size={18} />
    </div>
    <div>
    <strong>{isDoctor ? item.patient_name : item.doctor_name}</strong>
    <small>{new Date(item.starts_at).toLocaleString('en-IN', { dateStyle: 'full', timeStyle: 'short' })} · {item.reason}</small>
    </div>
    <span className="pill">{item.status}</span>
    </div>)}{!appointments.length && <p className="empty">No appointments yet.</p>}</section>{appointments.some(item => item.status === 'booked' && new Date(item.starts_at) > new Date()) && <section className="panel">
    <h3>Manage bookings</h3>{appointments.filter(item => item.status === 'booked' && new Date(item.starts_at) > new Date()).map(item => <div className="list-row" key={item.id}>
    <div>
    <strong>{isDoctor ? item.patient_name : item.doctor_name}</strong>
    <small>{new Date(item.starts_at).toLocaleString('en-IN')}</small>
    </div>
    <button className="secondary" disabled={busy} onClick={() => window.confirm('Cancel this appointment?') && run(async () => { await post(`/appointments/${item.id}/cancel`, {}); await refresh(); }, 'Appointment cancelled.')}>Cancel</button>
    </div>)}</section>}<ConsultationSharing /></>);
}
