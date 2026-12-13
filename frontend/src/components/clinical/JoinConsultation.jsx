import React, { useState } from 'react';
import { usePortal } from '../../context/PortalContext';

export default function JoinConsultation({ appointment }) {
  const { busy, post, run } = usePortal();
  const [entry, setEntry] = useState(null);

  if (appointment.consultation_type !== 'online' || appointment.status !== 'booked') return null;
  const starts = new Date(appointment.starts_at).getTime();
  const eligible = Date.now() >= starts - 300_000 && Date.now() < starts + 3_600_000;
  if (!eligible) return <small>Joining opens 5 minutes before the consultation.</small>;

  return <div>
    <button className="secondary" disabled={busy} onClick={() =>
      run(async () => setEntry(await post('/appointments/' + appointment.id + '/join', {})))
    }>Join Consultation</button>
    {entry?.mode === 'demo' && <p role="status">{entry.message}</p>}
    {entry?.mode === 'gateway' && <a href={entry.url} target="_blank" rel="noopener noreferrer">
      Open private video gateway
    </a>}
  </div>;
}
