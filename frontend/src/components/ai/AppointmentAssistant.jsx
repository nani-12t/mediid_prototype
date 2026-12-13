import React, { useState } from 'react';
import { MessageSquare } from 'lucide-react';
import { usePortal } from '../../context/PortalContext';

export default function AppointmentAssistant() {
  const { doctors, busy, run, post, refresh } = usePortal();
  const [selection, setDoctorId] = useState('');
  const [type, setType] = useState('in_person');
  const [message, setMessage] = useState('tomorrow morning');
  const [result, setResult] = useState(null);
  const [choice, setChoice] = useState(null);
  const doctorId = selection || doctors[0]?.id || '';

  function clear() {
    setResult(null);
    setChoice(null);
  }

  function search(event) {
    event.preventDefault();
    clear();
    run(async () => {
      const found = await post('/appointments/agent', { message, doctor_id: doctorId });
      setResult({ ...found, type, reason: message });
    });
  }

  function book() {
    run(async () => {
      await post('/appointments', { doctor_id: result.doctor_id, starts_at: choice.starts_at,
        reason: result.reason, consultation_type: result.type });
      clear();
      await refresh();
    }, 'Appointment booked.');
  }

  return <section className="panel agent">
    <div className="agent-head">
      <div className="row-icon"><MessageSquare size={20} /></div>
      <div><h3>Booking assistant</h3><p>Find a time, then confirm the slot to book.</p></div>
    </div>
    <form onSubmit={search}>
      <label>Consultation type
        <select value={type} disabled={busy} onChange={event => { setType(event.target.value); clear(); }}>
          <option value="in_person">In-person</option><option value="online">Online</option>
        </select>
      </label>
      <label>Doctor
        <select value={doctorId} disabled={busy || !doctors.length} onChange={event => { setDoctorId(event.target.value); clear(); }}>
          {!doctors.length && <option value="">No doctors available</option>}
          {doctors.map(doctor => <option key={doctor.id} value={doctor.id}>
            {doctor.name}{doctor.specialization ? ' - ' + doctor.specialization : ''}
          </option>)}
        </select>
      </label>
      <label>Appointment requirements
        <input value={message} onChange={event => { setMessage(event.target.value); clear(); }}
          placeholder="Tomorrow morning" minLength={2} maxLength={500} required disabled={busy} />
      </label>
      <button className="primary" disabled={busy || !doctorId}>{busy ? 'Working...' : 'Find Available Appointments'}</button>
    </form>
    {result && <div className="suggestions" aria-live="polite">
      <p>{result.message}</p>
      {result.appointments?.map(item => <div key={item.id} className="list-row">
        <span>{item.doctor_name} - {new Date(item.starts_at).toLocaleString('en-IN')} ({item.status})</span>
        {result.action === 'cancel' && <button className="secondary" disabled={busy} onClick={() =>
          window.confirm('Cancel this appointment?') && run(async () => {
            await post('/appointments/' + item.id + '/cancel', {});
            clear();
            await refresh();
          }, 'Appointment cancelled.')
        }>Confirm cancellation</button>}
      </div>)}
      {result.suggestions.map(slot => <button key={slot.starts_at} disabled={busy} className="slot"
        aria-pressed={choice?.starts_at === slot.starts_at} onClick={() => setChoice(slot)}>{slot.label}</button>)}
      {choice && <div className="list-row">
        <strong>{result.type === 'online' ? 'Online' : 'In-person'} consultation: {choice.label}</strong>
        <button className="primary" disabled={busy} onClick={book}>Confirm booking</button>
        <button className="secondary" disabled={busy} onClick={() => setChoice(null)}>Choose another time</button>
      </div>}
    </div>}
  </section>;
}
