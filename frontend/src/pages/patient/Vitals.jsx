import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function Vitals() {
  const { vitals, busy, patientId, run, post, refresh } = usePortal();

  return (<>
    <div className="section-heading">
    <div>
    <h2>Vital-sign monitoring</h2>
    <p>Track observations over time. Values here are records, not diagnoses.</p>
    </div>
    </div>
    <form className="panel vital-form" onSubmit={event => { event.preventDefault(); const fields = Object.fromEntries(new FormData(event.currentTarget)); const values = Object.fromEntries(Object.entries(fields).filter(([, value]) => value !== '').map(([key, value]) => [key, Number(value)])); run(async () => { await post(`/patients/${patientId}/vitals`, values); await refresh(); event.target.reset(); }, 'Vital reading recorded.'); }}>
    <div className="grid-fields">{[['systolic', 'Systolic BP', 'mmHg'], ['diastolic', 'Diastolic BP', 'mmHg'], ['heart_rate', 'Heart rate', 'bpm'], ['spo2', 'SpO₂', '%'], ['temperature_c', 'Temperature', '°C']].map(([key, label, unit]) => <label key={key}>{label} <small>{unit}</small>
    <input type="number" step={key === 'temperature_c' ? '0.1' : '1'} name={key} placeholder="—" />
    </label>)}</div>
    <button disabled={busy || !patientId} className="primary">Record reading</button>
    </form>
    <section className="panel">
    <h3>Recent readings</h3>{vitals.map(item => <div className="list-row" key={item.id}>
    <div className="row-icon">
    <HeartPulse size={18} />
    </div>
    <div>
    <strong>{[item.systolic && item.diastolic ? `${item.systolic}/${item.diastolic} mmHg` : null, item.heart_rate != null ? `${item.heart_rate} bpm` : null, item.spo2 != null ? `SpO₂ ${item.spo2}%` : null, item.temperature_c != null ? `${item.temperature_c}°C` : null].filter(Boolean).join(' · ')}</strong>
    <small>{new Date(item.recorded_at).toLocaleString('en-IN')}</small>
    </div>
    </div>)}{!vitals.length && <p className="empty">No readings yet.</p>}</section>
    </>);
}
