import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function Login() {
  const navigate = useNavigate();
  const { authenticate } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function login(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError('');
    try { await authenticate('login', values); navigate('/', { replace: true }); }
    catch (exception) { setError(exception.message); }
    finally { setBusy(false); }
  }
  return (<main className="login">
    <div className="login-hero">
    <div className="brand-mark">✳</div>
    <p className="eyebrow">MEDIID / RESEARCH PROTOTYPE</p>
    <h1>Care, connected<br />to evidence.</h1>
    <p>One secure workspace for medical documents, cited insights and coordinated appointments.</p>
    <div className="hero-line">
    <ShieldCheck size={18} /> Synthetic demonstration environment</div>
    </div>
    <form key="login" className="login-card" onSubmit={login}>
    <span className="eyebrow">WELCOME BACK</span>
    <h2>Sign in to your portal</h2>
    <label>Email<input name="email" type="email" defaultValue="patient@prototype.test" required />
    </label>
    <label>Password<input name="password" type="password" defaultValue="PrototypeDemo!2026" required />
    </label>
    <button disabled={busy} className="primary">Sign in</button>{error && <p className="error">{error}</p>}<button type="button" className="text-button" onClick={() => navigate('/register')}>Create a patient or researcher account</button>
    <p className="hint">Patient: patient@prototype.test<br />Doctor: doctor@prototype.test<br />Researcher: researcher@prototype.test<br />Reviewer: reviewer@prototype.test<br />Password: PrototypeDemo!2026</p>
    </form>
    </main>);
}
