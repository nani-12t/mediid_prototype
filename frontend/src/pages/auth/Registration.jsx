import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function Registration() {
  const navigate = useNavigate();
  const { authenticate } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function register(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError('');
    try { await authenticate('register', values); navigate('/', { replace: true }); }
    catch (exception) { setError(exception.message); }
    finally { setBusy(false); }
  }
  return (<main className="login">
    <div className="login-hero">
    <div className="brand-mark">✳</div>
    <p className="eyebrow">MEDIID / RESEARCH PROTOTYPE</p>
    <h1>Begin your<br />health workspace.</h1>
    <p>Create a synthetic patient or researcher account.</p>
    </div>
    <form key="register" className="login-card" onSubmit={register}>
    <span className="eyebrow">PROTOTYPE REGISTRATION</span>
    <h2>Create an account</h2>
    <label>Account type<select name="role"><option value="patient">Patient</option><option value="researcher">Researcher</option></select></label>
    <label>Name<input name="name" minLength="2" maxLength="120" required />
    </label>
    <label>Email<input name="email" type="email" required />
    </label>
    <label>Password<input name="password" type="password" minLength="12" required />
    </label>
    <button disabled={busy} className="primary">Create account</button>{error && <p className="error">{error}</p>}<button type="button" className="text-button" onClick={() => navigate('/login')}>Already have an account? Sign in</button>
    </form>
    </main>);
}
