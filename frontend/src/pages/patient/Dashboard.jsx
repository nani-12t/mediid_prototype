import React from 'react';
import JoinConsultation from '../../components/clinical/JoinConsultation';
import { usePortal } from '../../context/PortalContext';
import { Activity, FileText, HeartPulse, CalendarDays } from 'lucide-react';
export default function Dashboard() {
  const { user, isDoctor, documents, vitals, appointments, setTab } = usePortal();

  return (<>
    <div className="welcome">
    <div>
    <span className="eyebrow">{isDoctor ? 'CLINICAL VIEW' : 'PATIENT VIEW'}</span>
    <h2>{isDoctor ? 'Review with confidence.' : `Good to see you, ${user.name.split(' ')[0]}.`}</h2>
    <p>{isDoctor ? 'Explore source-linked patient records, then approve evidence summaries before they appear to patients.' : 'Keep your records, vital trends and appointments in one place.'}</p>
    </div>
    <div className="welcome-icon">
    <Activity size={44} />
    </div>
    </div>
    <div className="stats">
    <div className="stat">
    <FileText />
    <strong>{documents.length}</strong>
    <span>Documents</span>
    </div>
    <div className="stat">
    <HeartPulse />
    <strong>{vitals.length}</strong>
    <span>Vital readings</span>
    </div>
    <div className="stat">
    <CalendarDays />
    <strong>{appointments.length}</strong>
    <span>Appointments</span>
    </div>
    </div>
    <section className="panel">
    <div className="section-heading">
    <h3>Upcoming appointments</h3>
    <button className="text-button" onClick={() => setTab('appointments')}>View all →</button>
    </div>{appointments.filter(item => item.status === 'booked' && new Date(item.starts_at).getTime() + 3600000 > Date.now()).sort((a, b) => new Date(a.starts_at) - new Date(b.starts_at)).slice(0, 3).map(item => <div className="list-row" key={item.id}>
    <div className="row-icon">
    <CalendarDays size={18} />
    </div>
    <div>
    <strong>{isDoctor ? item.patient_name : item.doctor_name}</strong>
    <small>{new Date(item.starts_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</small>
    </div>
    <span className="pill">{item.consultation_type === 'online' ? 'Online' : 'In-person'}</span>
    <JoinConsultation appointment={item} />
    </div>)}{!appointments.length && <p className="empty">No appointments yet.</p>}</section>
    </>);
}
