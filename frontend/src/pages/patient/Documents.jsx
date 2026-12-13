import React from 'react';
import { usePortal } from '../../context/PortalContext';
import { FileText, UploadCloud } from 'lucide-react';
export default function Documents() {
  const { isDoctor, documents, busy, run, call, refresh } = usePortal();

  return (<>
    <div className="section-heading">
    <div>
    <h2>Medical documents</h2>
    <p>Original files are processed into page-linked evidence.</p>
    </div>
    </div>{!isDoctor && <form className="upload panel" onSubmit={event => { event.preventDefault(); const file = event.currentTarget.elements.document.files[0]; if (!file) return; const body = new FormData(); body.append('file', file); run(async () => { await call('/documents', { method: 'POST', body }); await refresh(); event.target.reset(); }, 'Document processed and indexed.'); }}>
    <UploadCloud size={30} />
    <div>
    <strong>Upload a medical document</strong>
    <p>PDF, PNG or JPEG • up to 10 MB • genuine extraction and OCR</p>
    </div>
    <input name="document" type="file" accept=".pdf,.png,.jpg,.jpeg" required />
    <button className="primary" disabled={busy}>Process document</button>
    </form>}<section className="panel">
    <h3>Indexed records</h3>{documents.map(item => <div className="list-row" key={item.id}>
    <div className="row-icon">
    <FileText size={18} />
    </div>
    <div>
    <strong>{item.filename}</strong>
    <small>{item.extraction_method} · {new Date(item.created_at).toLocaleDateString('en-IN')}</small>
    </div>
    <span className="pill">Indexed</span>
    </div>)}{!documents.length && <p className="empty">No documents available for this patient.</p>}</section>
    </>);
}
