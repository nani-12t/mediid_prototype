import ClinicalDrafts from '../../components/ai/ClinicalDrafts';
import React, { useState } from 'react';
import Citations from '../../components/medical/Citations';
import { usePortal } from '../../context/PortalContext';
import { Search } from 'lucide-react';
export default function Evidence() {
  const { isDoctor, summaries, busy, patientId, run, post, refresh } = usePortal();
  const [question, setQuestion] = useState('');
  const [generate, setGenerate] = useState(false);
  const [result, setResult] = useState(null);
  return (<>
    <div className="section-heading">
    <div>
    <h2>Evidence search</h2>
    <p>Answers are assembled from retrieved document passages and link to their source pages.</p>
    </div>
    </div>
    <form className="panel query" onSubmit={event => { event.preventDefault(); run(async () => setResult(await post(`/patients/${patientId}/ask`, { question, generate }))); }}>
    <label>Ask about the documents<input value={question} onChange={event => setQuestion(event.target.value)} placeholder="What did the lab report say about hemoglobin?" minLength={2} required />
    </label>
    <label><input type="checkbox" checked={generate} onChange={event => setGenerate(event.target.checked)} /> Generate from cited records</label><button disabled={busy || !patientId} className="primary">
    <Search size={17} /> Search evidence</button>
    </form>{result && <section className="panel result">
    <p className="eyebrow">SOURCE-GROUNDED ANSWER</p>
    <p>{result.answer}</p><small>{({ "local-llm": "Generated from cited records", "provider-llm": "Generated from cited records", "extractive-fallback": "Extractive fallback", extractive: "Extractive evidence", "insufficient-evidence": "Insufficient evidence" })[result.generation]}</small><Citations citations={result.citations} />{isDoctor && result.citations.length > 0 && <button className="secondary" disabled={busy} onClick={() => run(async () => { await post(`/patients/${patientId}/summaries`, { question }); await refresh(); }, 'Draft summary saved for doctor review.')}>Save as draft summary</button>}</section>}<ClinicalDrafts />
    </>);
}
