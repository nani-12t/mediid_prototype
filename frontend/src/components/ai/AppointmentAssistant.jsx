import React, { useState } from 'react';
import { usePortal } from '../../context/PortalContext';
import { MessageSquare } from 'lucide-react';
export default function AppointmentAssistant() {
  const { doctors, busy, run, post, refresh } = usePortal();
  const [selection, setDoctorId] = useState('');
  const doctorId = selection || doctors[0]?.id || '';
  const [agentText, setAgentText] = useState('tomorrow morning');
  const [agentResult, setAgentResult] = useState(null);
  return (<section className="panel agent">
    <div className="agent-head">
    <div className="row-icon">
    <MessageSquare size={20} />
    </div>
    <div>
    <h3>Booking assistant</h3>
    <p>Searches available slots; booking only happens after you select one.</p>
    </div>
    </div>
    <label>Doctor<select value={doctorId} onChange={event => { setDoctorId(event.target.value); setAgentResult(null); }}>{doctors.map(doctor => <option key={doctor.id} value={doctor.id}>{doctor.name}</option>)}</select>
    </label>
    <form onSubmit={event => { event.preventDefault(); run(async () => setAgentResult(await post('/appointments/agent', { message: agentText, doctor_id: doctorId }))); }}>
    <input value={agentText} onChange={event => setAgentText(event.target.value)} placeholder="Tomorrow morning" required />
    <button className="primary" disabled={busy}>Find times</button>
    </form>{agentResult && <div className="suggestions">
    <p>{agentResult.message}</p>{agentResult.appointments?.map(item => <div key={item.id}>
      {item.doctor_name} ? {new Date(item.starts_at).toLocaleString('en-IN')}
      {agentResult.action === 'cancel' && <button className="secondary" disabled={busy} onClick={() => window.confirm('Cancel this appointment?') && run(async () => { await post('/appointments/' + item.id + '/cancel', {}); await refresh(); setAgentResult(null); }, 'Appointment cancelled.')}>Confirm cancellation</button>}
    </div>)}{agentResult.suggestions.map(slot => <button key={slot.starts_at} disabled={busy} className="slot" onClick={() => window.confirm(`Book ${slot.label}?`) && run(async () => { await post('/appointments', { doctor_id: agentResult.doctor_id, starts_at: slot.starts_at, reason: agentText }); await refresh(); setAgentResult(null); }, 'Appointment booked.')}>{slot.label}</button>)}</div>}</section>);
}
