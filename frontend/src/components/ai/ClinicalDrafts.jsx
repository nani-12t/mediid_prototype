import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function ClinicalDrafts() {
  const { isDoctor, busy, run, post, refresh, summaries } = usePortal();
  return (<section className="panel">
    <h3>Clinical summaries</h3>
    <p className="muted">{isDoctor ? 'Drafts remain private until you approve them.' : 'Only doctor-approved summaries are shown here.'}</p>{summaries.map(item => <div className="summary" key={item.id}>
    <div className="section-heading">
    <strong>{item.question}</strong>
    <span className={'pill ' + (item.approved ? 'approved' : '')}>{item.approved ? 'Doctor approved' : 'Draft'}</span>
    </div>
    <p>{item.answer}</p>
    <div className="citations">{item.citations.map((citation, index) => <span key={citation.chunk_id}>[{index + 1}] {citation.filename}, p. {citation.page}</span>)}</div>{isDoctor && !item.approved && <button className="secondary" disabled={busy} onClick={() => run(async () => { await post(`/summaries/${item.id}/approve`, {}); await refresh(); }, 'Summary approved.')}>Approve summary</button>}</div>)}{!summaries.length && <p className="empty">No summaries yet.</p>}</section>);
}
