import React from 'react';
import { Activity, CalendarDays, FileText, HeartPulse, LogOut, Search, ShieldCheck } from 'lucide-react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { usePortal } from '../context/PortalContext';

export default function PortalLayout() {
  const { signOut } = useAuth();
  const { user, isDoctor, patientId, patients, setPatientId, error, notice, busy } = usePortal();
  const { pathname } = useLocation();
  const researchRole = user.role === "researcher" || user.role === "reviewer";
  const nav = researchRole ? [
    ["overview", Activity, "Overview"],
    ["requirements", FileText, "Requirements"],
    ["submissions", Search, "Review submissions"],
    ...(user.role === "researcher" ? [
      ["datasets", ShieldCheck, "Approved datasets"], ["compensation", Activity, "Compensation"],
      ["research", Search, "Research evaluation"], ["profile", Activity, "Profile"],
    ] : []),
  ] : [
    ['overview', Activity, 'Overview'],
    ...(!isDoctor ? [['medical-id', ShieldCheck, 'Medical ID'], ['opportunities', Search, 'Research opportunities'], ['my-submissions', FileText, 'My submissions']] : []),
    ['documents', FileText, 'Documents'], ['history', FileText, 'Medical history'],
    ['insights', Search, 'Evidence & summaries'], ['vitals', HeartPulse, 'Vitals'],
    ['appointments', CalendarDays, 'Appointments'],
    ...(isDoctor ? [['research', Activity, 'Research evaluation']] : []),
  ];
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">&#10035;</div><div>MEDIID<span>PROTOTYPE</span></div></div>
      <div className="portal-label">{user.role.toUpperCase()} PORTAL</div>
      <nav aria-label="Portal">{nav.map(([key, Icon, label]) => (
        <NavLink key={key} to={'/' + key}><Icon size={19} />{label}</NavLink>
      ))}</nav>
      <div className="sidebar-bottom">
        <div className="avatar">{user.name.split(' ').map(word => word[0]).slice(0, 2).join('')}</div>
        <div className="identity"><strong>{user.name}</strong><span>{user.role}</span></div>
        <button aria-label="Sign out" title="Sign out" onClick={signOut}><LogOut size={18} /></button>
      </div>
    </aside>
    <main className="content">
      <header><div><p className="eyebrow">{researchRole || pathname === '/research' ? 'SYNTHETIC RESEARCH' : isDoctor ? 'CLINICAL WORKSPACE' : 'YOUR HEALTH WORKSPACE'}</p>
        <h1>{nav.find(item => '/' + item[0] === pathname)?.[2] || 'Research requirement'}</h1></div>
        <div className="header-badge"><ShieldCheck size={17} /> Private prototype</div>
      </header>
      {isDoctor && pathname !== '/research' && pathname !== '/appointments' && <label className="patient-select">Viewing patient
        <select disabled={busy} value={patientId} onChange={event => setPatientId(event.target.value)}>
          {!patients.length && <option value="">No consultations with access</option>}
          {patients.map(patient => <option value={patient.id} key={patient.id}>{patient.name}</option>)}
        </select>
      </label>}
      {error && <div role="alert" className="banner error">{error}</div>}
      {notice && <div role="status" className="banner success">{notice}</div>}
      <Outlet key={pathname === '/research' ? 'research' : patientId} />
    </main>
  </div>;
}
