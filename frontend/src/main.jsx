import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Activity, CalendarDays, CheckCircle2, FileText, HeartPulse, LogOut, MessageSquare, Search, ShieldCheck, UploadCloud } from 'lucide-react';
import { request } from './api';
import './style.css';

function App() {
  const [token, setToken] = useState(sessionStorage.getItem('prototype_token') || '');
  const [user, setUser] = useState(null);
  const [tab, setTab] = useState('overview');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [appointments, setAppointments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [patients, setPatients] = useState([]);
  const [patientId, setPatientId] = useState('');
  const [documents, setDocuments] = useState([]);
  const [vitals, setVitals] = useState([]);
  const [summaries, setSummaries] = useState([]);
  const [encounters, setEncounters] = useState([]);
  const [prescriptions, setPrescriptions] = useState([]);
  const [digitalId, setDigitalId] = useState(null);
  const [research, setResearch] = useState(null);
  const [registering, setRegistering] = useState(false);
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [agentText, setAgentText] = useState('tomorrow morning');
  const [doctorId, setDoctorId] = useState('');
  const [agentResult, setAgentResult] = useState(null);

  const call = (path, options) => request(path, token, options);
  const post = (path, body) => call(path, { method: 'POST', body: JSON.stringify(body) });
  const run = async (task, success) => {
    setBusy(true); setError(''); setNotice('');
    try { await task(); if (success) setNotice(success); }
    catch (exception) { setError(exception.message); }
    finally { setBusy(false); }
  };

  useEffect(() => {
    if (!token) return;
    request('/me', token).then(setUser).catch(() => { sessionStorage.removeItem('prototype_token'); setToken(''); });
  }, [token]);

  useEffect(() => { if (user) setTab('overview'); }, [user?.id]);

  useEffect(() => {
    if (!user) return;
    Promise.all([call('/appointments'), call('/doctors')]).then(([a, d]) => { setAppointments(a); setDoctors(d); if (!doctorId && d[0]) setDoctorId(d[0].id); }).catch(exception => setError(exception.message));
    if (user.role === 'doctor') { call('/patients').then(items => { setPatients(items); if (!patientId && items[0]) setPatientId(items[0].id); }).catch(exception => setError(exception.message)); call('/research/evaluation').then(setResearch).catch(exception => setError(exception.message)); }
    else { setPatientId(user.id); call('/me/digital-id').then(setDigitalId).catch(exception => setError(exception.message)); }
  }, [user]);

  useEffect(() => {
    if (!patientId || !user) return;
    Promise.all([call(`/patients/${patientId}/documents`), call(`/patients/${patientId}/vitals`), call(`/patients/${patientId}/summaries`), call(`/patients/${patientId}/encounters`), call(`/patients/${patientId}/prescriptions`)]).then(([d, v, s, e, p]) => { setDocuments(d); setVitals(v); setSummaries(s); setEncounters(e); setPrescriptions(p); }).catch(exception => setError(exception.message));
  }, [patientId, user]);

  const refresh = async () => {
    const [a, d, v, s, e, p] = await Promise.all([call('/appointments'), call(`/patients/${patientId}/documents`), call(`/patients/${patientId}/vitals`), call(`/patients/${patientId}/summaries`), call(`/patients/${patientId}/encounters`), call(`/patients/${patientId}/prescriptions`)]);
    setAppointments(a); setDocuments(d); setVitals(v); setSummaries(s); setEncounters(e); setPrescriptions(p);
  };

  const login = event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    run(async () => {
      const data = await request('/auth/login', '', { method: 'POST', body: JSON.stringify(Object.fromEntries(form)) });
      sessionStorage.setItem('prototype_token', data.token);
      setToken(data.token);
    });
  };

  const register = event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    run(async () => {
      const data = await request('/auth/register', '', { method: 'POST', body: JSON.stringify(Object.fromEntries(form)) });
      sessionStorage.setItem('prototype_token', data.token);
      setToken(data.token);
    });
  };

  if (!user && registering) return <main className="login"><div className="login-hero"><div className="brand-mark">✳</div><p className="eyebrow">MEDIID / RESEARCH PROTOTYPE</p><h1>Begin your<br />health workspace.</h1><p>Create a synthetic patient account for the standalone prototype.</p></div><form key="register" className="login-card" onSubmit={register}><span className="eyebrow">PATIENT REGISTRATION</span><h2>Create an account</h2><label>Name<input name="name" minLength="2" maxLength="120" required /></label><label>Email<input name="email" type="email" required /></label><label>Password<input name="password" type="password" minLength="12" required /></label><button disabled={busy} className="primary">Create patient account</button>{error && <p className="error">{error}</p>}<button type="button" className="text-button" onClick={() => setRegistering(false)}>Already have an account? Sign in</button></form></main>;

  if (!user) return <main className="login"><div className="login-hero"><div className="brand-mark">✳</div><p className="eyebrow">MEDIID / RESEARCH PROTOTYPE</p><h1>Care, connected<br />to evidence.</h1><p>One secure workspace for medical documents, cited insights and coordinated appointments.</p><div className="hero-line"><ShieldCheck size={18} /> Synthetic demonstration environment</div></div><form key="login" className="login-card" onSubmit={login}><span className="eyebrow">WELCOME BACK</span><h2>Sign in to your portal</h2><label>Email<input name="email" type="email" defaultValue="patient@prototype.test" required /></label><label>Password<input name="password" type="password" defaultValue="PrototypeDemo!2026" required /></label><button disabled={busy} className="primary">Sign in</button>{error && <p className="error">{error}</p>}<button type="button" className="text-button" onClick={() => { setError(""); setRegistering(true); }}>Create a patient account</button><p className="hint">Patient: patient@prototype.test<br />Doctor: doctor@prototype.test<br />Password: PrototypeDemo!2026</p></form></main>;

  const isDoctor = user.role === 'doctor';
  const nav = [
    ['overview', Activity, 'Overview'], ...(!isDoctor ? [['medical-id', ShieldCheck, 'Medical ID']] : []), ['documents', FileText, 'Documents'], ['history', FileText, 'Medical history'], ['insights', Search, 'Evidence & summaries'], ['vitals', HeartPulse, 'Vitals'], ['appointments', CalendarDays, 'Appointments'], ...(isDoctor ? [['research', Activity, 'Research evaluation']] : [])
  ];

  return <div className="shell"><aside className="sidebar"><div className="brand"><div className="brand-mark">✳</div><div>MEDIID<span>PROTOTYPE</span></div></div><div className="portal-label">{isDoctor ? 'DOCTOR PORTAL' : 'PATIENT PORTAL'}</div><nav>{nav.map(([key, Icon, label]) => <button key={key} className={tab === key ? 'active' : ''} onClick={() => { setTab(key); setError(''); setNotice(''); }}><Icon size={19} />{label}</button>)}</nav><div className="sidebar-bottom"><div className="avatar">{user.name.split(' ').map(word => word[0]).slice(0, 2).join('')}</div><div className="identity"><strong>{user.name}</strong><span>{user.role}</span></div><button title="Sign out" onClick={() => { sessionStorage.removeItem('prototype_token'); setToken(''); setUser(null); }}><LogOut size={18} /></button></div></aside><main className="content"><header><div><p className="eyebrow">{isDoctor ? 'CLINICAL WORKSPACE' : 'YOUR HEALTH WORKSPACE'}</p><h1>{nav.find(item => item[0] === tab)?.[2]}</h1></div><div className="header-badge"><ShieldCheck size={17} /> Private prototype</div></header>{isDoctor && <div className="patient-select"><span>Viewing patient</span><select value={patientId} onChange={event => { setPatientId(event.target.value); setResult(null); }}>{patients.map(patient => <option value={patient.id} key={patient.id}>{patient.name}</option>)}</select></div>}{error && <div className="banner error">{error}</div>}{notice && <div className="banner success">{notice}</div>}

  {tab === 'overview' && <><div className="welcome"><div><span className="eyebrow">{isDoctor ? 'CLINICAL VIEW' : 'PATIENT VIEW'}</span><h2>{isDoctor ? 'Review with confidence.' : `Good to see you, ${user.name.split(' ')[0]}.`}</h2><p>{isDoctor ? 'Explore source-linked patient records, then approve evidence summaries before they appear to patients.' : 'Keep your records, vital trends and appointments in one place.'}</p></div><div className="welcome-icon"><Activity size={44} /></div></div><div className="stats"><div className="stat"><FileText /><strong>{documents.length}</strong><span>Documents</span></div><div className="stat"><HeartPulse /><strong>{vitals.length}</strong><span>Vital readings</span></div><div className="stat"><CalendarDays /><strong>{appointments.length}</strong><span>Appointments</span></div></div><section className="panel"><div className="section-heading"><h3>Upcoming appointments</h3><button className="text-button" onClick={() => setTab('appointments')}>View all →</button></div>{appointments.filter(item => item.status === 'booked').slice(0, 3).map(item => <div className="list-row" key={item.id}><div className="row-icon"><CalendarDays size={18} /></div><div><strong>{isDoctor ? item.patient_name : item.doctor_name}</strong><small>{new Date(item.starts_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</small></div><span className="pill">Booked</span></div>)}{!appointments.length && <p className="empty">No appointments yet.</p>}</section></>}

  {tab === 'documents' && <><div className="section-heading"><div><h2>Medical documents</h2><p>Original files are processed into page-linked evidence.</p></div></div>{!isDoctor && <form className="upload panel" onSubmit={event => { event.preventDefault(); const file = event.currentTarget.elements.document.files[0]; if (!file) return; const body = new FormData(); body.append('file', file); run(async () => { await call('/documents', { method: 'POST', body }); await refresh(); event.target.reset(); }, 'Document processed and indexed.'); }}><UploadCloud size={30} /><div><strong>Upload a medical document</strong><p>PDF, PNG or JPEG • up to 10 MB • genuine extraction and OCR</p></div><input name="document" type="file" accept=".pdf,.png,.jpg,.jpeg" required /><button className="primary" disabled={busy}>Process document</button></form>}<section className="panel"><h3>Indexed records</h3>{documents.map(item => <div className="list-row" key={item.id}><div className="row-icon"><FileText size={18} /></div><div><strong>{item.filename}</strong><small>{item.extraction_method} · {new Date(item.created_at).toLocaleDateString('en-IN')}</small></div><span className="pill">Indexed</span></div>)}{!documents.length && <p className="empty">No documents available for this patient.</p>}</section></>}

  {tab === 'insights' && <><div className="section-heading"><div><h2>Evidence search</h2><p>Answers are assembled from retrieved document passages and link to their source pages.</p></div></div><form className="panel query" onSubmit={event => { event.preventDefault(); run(async () => setResult(await post(`/patients/${patientId}/ask`, { question }))); }}><label>Ask about the documents<input value={question} onChange={event => setQuestion(event.target.value)} placeholder="What did the lab report say about hemoglobin?" minLength={2} required /></label><button disabled={busy || !patientId} className="primary"><Search size={17} /> Search evidence</button></form>{result && <section className="panel result"><p className="eyebrow">SOURCE-GROUNDED ANSWER</p><p>{result.answer}</p>{result.citations.map((citation, index) => <div className="citation" key={citation.chunk_id}><FileText size={16} /> [{index + 1}] {citation.filename}, page {citation.page}</div>)}{isDoctor && result.citations.length > 0 && <button className="secondary" disabled={busy} onClick={() => run(async () => { await post(`/patients/${patientId}/summaries`, { question }); await refresh(); }, 'Draft summary saved for doctor review.')}>Save as draft summary</button>}</section>}<section className="panel"><h3>Clinical summaries</h3><p className="muted">{isDoctor ? 'Drafts remain private until you approve them.' : 'Only doctor-approved summaries are shown here.'}</p>{summaries.map(item => <div className="summary" key={item.id}><div className="section-heading"><strong>{item.question}</strong><span className={'pill ' + (item.approved ? 'approved' : '')}>{item.approved ? 'Doctor approved' : 'Draft'}</span></div><p>{item.answer}</p><div className="citations">{item.citations.map((citation, index) => <span key={citation.chunk_id}>[{index + 1}] {citation.filename}, p. {citation.page}</span>)}</div>{isDoctor && !item.approved && <button className="secondary" disabled={busy} onClick={() => run(async () => { await post(`/summaries/${item.id}/approve`, {}); await refresh(); }, 'Summary approved.')}>Approve summary</button>}</div>)}{!summaries.length && <p className="empty">No summaries yet.</p>}</section></>}

  {tab === 'vitals' && <><div className="section-heading"><div><h2>Vital-sign monitoring</h2><p>Track observations over time. Values here are records, not diagnoses.</p></div></div><form className="panel vital-form" onSubmit={event => { event.preventDefault(); const fields = Object.fromEntries(new FormData(event.currentTarget)); const values = Object.fromEntries(Object.entries(fields).filter(([, value]) => value !== '').map(([key, value]) => [key, Number(value)])); run(async () => { await post(`/patients/${patientId}/vitals`, values); await refresh(); event.target.reset(); }, 'Vital reading recorded.'); }}><div className="grid-fields">{[['systolic', 'Systolic BP', 'mmHg'], ['diastolic', 'Diastolic BP', 'mmHg'], ['heart_rate', 'Heart rate', 'bpm'], ['spo2', 'SpO₂', '%'], ['temperature_c', 'Temperature', '°C']].map(([key, label, unit]) => <label key={key}>{label} <small>{unit}</small><input type="number" step={key === 'temperature_c' ? '0.1' : '1'} name={key} placeholder="—" /></label>)}</div><button disabled={busy || !patientId} className="primary">Record reading</button></form><section className="panel"><h3>Recent readings</h3>{vitals.map(item => <div className="list-row" key={item.id}><div className="row-icon"><HeartPulse size={18} /></div><div><strong>{[item.systolic && item.diastolic ? `${item.systolic}/${item.diastolic} mmHg` : null, item.heart_rate != null ? `${item.heart_rate} bpm` : null, item.spo2 != null ? `SpO₂ ${item.spo2}%` : null, item.temperature_c != null ? `${item.temperature_c}°C` : null].filter(Boolean).join(' · ')}</strong><small>{new Date(item.recorded_at).toLocaleString('en-IN')}</small></div></div>)}{!vitals.length && <p className="empty">No readings yet.</p>}</section></>}

  {tab === 'appointments' && <><div className="section-heading"><div><h2>Appointments</h2><p>{isDoctor ? 'Your scheduled consultations.' : 'Find a consultation time in natural language, then confirm a suggested slot.'}</p></div></div>{!isDoctor && <section className="panel agent"><div className="agent-head"><div className="row-icon"><MessageSquare size={20} /></div><div><h3>Booking assistant</h3><p>Searches available slots; booking only happens after you select one.</p></div></div><label>Doctor<select value={doctorId} onChange={event => { setDoctorId(event.target.value); setAgentResult(null); }}>{doctors.map(doctor => <option key={doctor.id} value={doctor.id}>{doctor.name}</option>)}</select></label><form onSubmit={event => { event.preventDefault(); run(async () => setAgentResult(await post('/appointments/agent', { message: agentText, doctor_id: doctorId }))); }}><input value={agentText} onChange={event => setAgentText(event.target.value)} placeholder="Tomorrow morning" required /><button className="primary" disabled={busy}>Find times</button></form>{agentResult && <div className="suggestions"><p>{agentResult.message}</p>{agentResult.suggestions.map(slot => <button key={slot.starts_at} disabled={busy} className="slot" onClick={() => window.confirm(`Book ${slot.label}?`) && run(async () => { await post('/appointments', { doctor_id: agentResult.doctor_id, starts_at: slot.starts_at, reason: agentText }); await refresh(); setAgentResult(null); }, 'Appointment booked.')}>{slot.label}</button>)}</div>}</section>}<section className="panel"><h3>Schedule</h3>{appointments.map(item => <div className="list-row" key={item.id}><div className="row-icon"><CalendarDays size={18} /></div><div><strong>{isDoctor ? item.patient_name : item.doctor_name}</strong><small>{new Date(item.starts_at).toLocaleString('en-IN', { dateStyle: 'full', timeStyle: 'short' })} · {item.reason}</small></div><span className="pill">{item.status}</span></div>)}{!appointments.length && <p className="empty">No appointments yet.</p>}</section></>}
  {tab === 'appointments' && appointments.some(item => item.status === 'booked' && new Date(item.starts_at) > new Date()) && <section className="panel"><h3>Manage bookings</h3>{appointments.filter(item => item.status === 'booked' && new Date(item.starts_at) > new Date()).map(item => <div className="list-row" key={item.id}><div><strong>{isDoctor ? item.patient_name : item.doctor_name}</strong><small>{new Date(item.starts_at).toLocaleString('en-IN')}</small></div><button className="secondary" disabled={busy} onClick={() => window.confirm('Cancel this appointment?') && run(async () => { await post(`/appointments/${item.id}/cancel`, {}); await refresh(); }, 'Appointment cancelled.')}>Cancel</button></div>)}</section>}

  {tab === 'medical-id' && !isDoctor && <section className="panel medical-id"><h2>Digital medical ID</h2><p>This synthetic QR code contains only the identifier, not medical details.</p>{digitalId && <><img src={digitalId.qr_png_data_url} alt="QR code for synthetic medical ID" /><strong>{digitalId.medical_id}</strong></>}</section>}

  {tab === 'history' && <><h2>Medical history</h2><section className="panel"><h3>Clinical encounters</h3>{isDoctor && patientId && <form className="history-form" onSubmit={event => { event.preventDefault(); const values = Object.fromEntries(new FormData(event.currentTarget)); run(async () => { await post(`/patients/${patientId}/encounters`, values); await refresh(); event.target.reset(); }, 'Encounter recorded.'); }}><label>Subjective<textarea name="subjective" maxLength="4000" /></label><label>Objective<textarea name="objective" maxLength="4000" /></label><label>Assessment<textarea name="assessment" maxLength="4000" /></label><label>Plan<textarea name="plan" maxLength="4000" /></label><button className="primary" disabled={busy}>Save encounter</button></form>}{encounters.map(item => <div className="summary" key={item.id}><strong>{new Date(item.occurred_at).toLocaleDateString('en-IN')}</strong>{[['Subjective', item.subjective], ['Objective', item.objective], ['Assessment', item.assessment], ['Plan', item.plan]].filter(([, value]) => value).map(([label, value]) => <p key={label}><b>{label}:</b> {value}</p>)}</div>)}{!encounters.length && <p className="empty">No encounters recorded.</p>}</section><section className="panel"><h3>Prescriptions</h3>{isDoctor && patientId && <form className="history-form" onSubmit={event => { event.preventDefault(); const values = Object.fromEntries(new FormData(event.currentTarget)); run(async () => { await post(`/patients/${patientId}/prescriptions`, values); await refresh(); event.target.reset(); }, 'Prescription recorded.'); }}><label>Medication<input name="medication" required minLength="2" maxLength="200" /></label><label>Dosage<input name="dosage" required minLength="2" maxLength="200" /></label><label>Instructions<textarea name="instructions" maxLength="1000" /></label><button className="primary" disabled={busy}>Save prescription</button></form>}{prescriptions.map(item => <div className="summary" key={item.id}><strong>{item.medication} — {item.dosage}</strong><p>{item.instructions}</p><small>{new Date(item.issued_at).toLocaleDateString('en-IN')}</small></div>)}{!prescriptions.length && <p className="empty">No prescriptions recorded.</p>}</section></>}
  {tab === 'research' && isDoctor && <section className="panel"><h2>Research evaluation</h2><p>{research?.scope}</p><p className="muted">LLM-only baseline: {research?.llm_baseline}. Faithfulness: {research?.faithfulness}. Unsupported-claim rate: {research?.unsupported_claim_rate}.</p>{research && <div className="research-table"><table><thead><tr><th>Retrieval</th><th>Recall@1</th><th>Recall@3</th><th>Citation recall</th><th>Citation correctness</th><th>Abstention</th><th>Mean latency</th></tr></thead><tbody>{Object.entries(research.results).map(([mode, item]) => <tr key={mode}><td>{mode}</td><td>{Math.round(item.retrieval_recall_at_1 * 100)}%</td><td>{Math.round(item.retrieval_recall_at_3 * 100)}%</td><td>{Math.round(item.answer_citation_recall * 100)}%</td><td>{Math.round(item.citation_set_correctness * 100)}%</td><td>{Math.round(item.unanswerable_abstention_rate * 100)}%</td><td>{item.mean_answer_latency_ms} ms</td></tr>)}</tbody></table></div>}</section>}
  </main></div>;
}

createRoot(document.getElementById('root')).render(<App />);
