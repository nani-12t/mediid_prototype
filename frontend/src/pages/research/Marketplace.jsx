import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { usePortal } from '../../context/PortalContext';

const base = '/marketplace';

export function useMarketplace(resource) {
  const { call } = usePortal();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const path = base + resource;
  async function reload() {
    setData(await call(path));
  }
  useEffect(() => {
    let live = true;
    call(path).then(value => { if (live) setData(value); }).catch(err => {
      if (live) setError(err.message);
    });
    return () => { live = false; };
  }, [call, path]);
  return { data, reload, error };
}

export function CollectionStatus({ data, error, empty }) {
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p role="status">Loading...</p>;
  if (data.length === 0) return <p className="empty">{empty}</p>;
  return null;
}

export function RequirementDetails({ item }) {
  return <>
    <h3>{item.title}</h3>
    <p>{item.organization} - {item.objective}</p>
    <p>{item.description}</p>
    <dl className="research-details">
      <dt>Intended use</dt><dd>{item.purpose}</dd>
      <dt>Eligibility</dt><dd>{item.eligibility}</dd>
      <dt>Categories</dt><dd>{item.categories.join(', ')}</dd>
      <dt>Target quantity</dt><dd>{item.sample_quantity}</dd>
      <dt>Retention</dt><dd>{item.retention_days} days of approved access</dd>
      <dt>Deadline</dt><dd>{new Date(item.deadline).toLocaleString()}</dd>
      <dt>Simulated compensation</dt><dd>{item.currency} {item.amount} per accepted sample</dd>
      <dt>Proposed budget</dt><dd>{item.currency} {item.budget}</dd>
    </dl>
  </>;
}

export function ResearchDashboard() {
  const { user } = usePortal();
  const requirements = useMarketplace('/requirements');
  const submissions = useMarketplace('/submissions');
  return <section className="panel">
    <h2>{user.role === 'reviewer' ? 'Independent review' : 'Research workspace'}</h2>
    <p>Work with approved synthetic research fixtures only. This portal does not have access to clinical files.</p>
    {requirements.error && <p role="alert">{requirements.error}</p>}
    {submissions.error && <p role="alert">{submissions.error}</p>}
    <div className="stats">
      <div className="stat"><strong>{requirements.data?.length ?? '...'}</strong><span>Requirements</span></div>
      <div className="stat"><strong>{submissions.data?.filter(row => row.state === 'pending').length ?? '...'}</strong><span>Pending submissions</span></div>
      <div className="stat"><strong>{submissions.data?.filter(row => row.state === 'approved').length ?? '...'}</strong><span>Approved submissions</span></div>
    </div>
    <Link to="/requirements">View requirements</Link>
  </section>;
}

export function Requirements() {
  const { user, busy, run, post } = usePortal();
  const { data, error, reload } = useMarketplace('/requirements');
  const reviewer = user.role === 'reviewer';
  const moves = reviewer ? { pending_review: [['active', 'Approve requirement'], ['draft', 'Return to draft']] }
    : { draft: [['pending_review', 'Request review']], pending_review: [['draft', 'Return to draft']],
        active: [['closed', 'Close submissions']], closed: [['completed', 'Mark completed']] };
  return <section className="panel">
    {!reviewer && <Link to="/requirements/new" className="secondary">Post research requirement</Link>}
    <CollectionStatus data={data} error={error} empty="No research requirements." />
    {data?.map(item => <article key={item.id} className="research-item">
      <RequirementDetails item={item} />
      <span className="pill">{item.state.replaceAll('_', ' ')}</span>
      <div className="research-actions">
        {!reviewer && item.state === 'draft' && <Link to={'/requirements/' + item.id + '/edit'}>Edit draft</Link>}
        {moves[item.state]?.map(([state, label]) => <button className="secondary" key={state} disabled={busy}
          onClick={() => run(async () => {
            await post(base + '/requirements/' + item.id + '/state', { state });
            await reload();
          }, 'Requirement updated.')}>{label}</button>)}
      </div>
    </article>)}
  </section>;
}

const requirementFields = [
  ['title', 'Research title'], ['organization', 'Researcher or organization name'],
  ['objective', 'Research objective', 'textarea'], ['description', 'Detailed research description', 'textarea'],
  ['eligibility', 'Eligibility criteria', 'textarea'], ['purpose', 'Intended use', 'textarea'],
  ['sample_quantity', 'Target sample quantity', 'number', 1], ['retention_days', 'Data retention (days)', 'number', 1],
  ['deadline', 'Submission deadline', 'datetime-local'], ['amount', 'Simulated compensation per accepted sample', 'number', 0, '0.01'],
  ['budget', 'Total proposed budget', 'number', 0, '0.01'],
];

function localDate(value) {
  if (!value) return '';
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function RequirementForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { busy, run, post } = usePortal();
  const catalog = useMarketplace('/catalog');
  const requirements = useMarketplace('/requirements');
  const draft = requirements.data?.find(item => item.id === id);
  if (id && !requirements.data) return <CollectionStatus data={requirements.data} error={requirements.error} />;
  if (id && draft?.state !== 'draft') return <p>That draft is unavailable.</p>;
  if (!catalog.data) return <CollectionStatus data={catalog.data} error={catalog.error} />;
  return <section className="panel">
    <h2>{id ? 'Edit draft requirement' : 'Post research requirement'}</h2>
    <form key={id || 'new'} className="research-form" onSubmit={event => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const values = Object.fromEntries(form);
      values.categories = form.getAll('categories');
      values.deadline = new Date(values.deadline).toISOString();
      run(async () => {
        await post(base + '/requirements' + (id ? '/' + id : ''), values);
        navigate('/requirements');
      }, 'Draft saved. Request independent review to publish it.');
    }}>
      {requirementFields.map(([name, label, type = 'text', min, step = '1']) => <label key={name}>
        {label}
        {type === 'textarea'
          ? <textarea name={name} defaultValue={draft?.[name]} maxLength={5000} minLength={2} required />
          : <input name={name} type={type} min={min} step={type === 'number' ? step : undefined}
              defaultValue={type === 'datetime-local' ? localDate(draft?.[name]) : draft?.[name]} required />}
      </label>)}
      <label>Currency<select name="currency" defaultValue={draft?.currency || 'INR'}>
        {['INR', 'USD', 'EUR', 'GBP'].map(code => <option key={code}>{code}</option>)}</select></label>
      <fieldset><legend>Required data categories</legend>
        {catalog.data.categories.map(category => <label className="check-label" key={category}>
          <input type="checkbox" name="categories" value={category} defaultChecked={draft?.categories.includes(category)} />{category}
        </label>)}
      </fieldset>
      <button className="primary" disabled={busy}>Save draft</button>
    </form>
  </section>;
}

export function Submissions() {
  const { user, busy, run, post, call } = usePortal();
  const { data, error, reload } = useMarketplace('/submissions');
  const [preview, setPreview] = useState(null);
  function action(row, endpoint, body, message) {
    run(async () => {
      await post(base + '/submissions/' + row.id + '/' + endpoint, body);
      await reload();
    }, message);
  }
  return <section className="panel">
    <CollectionStatus data={data} error={error} empty="No submissions yet." />
    {data?.map(row => <article className="research-item" key={row.id}>
      <h3>{row.requirement_title}</h3><p>{row.category} - {row.state}</p>
      {row.compensation && <p>Simulated compensation: {row.compensation.currency} {row.compensation.amount} ({row.compensation.state})</p>}
      {user.role === 'patient' && ['pending', 'approved'].includes(row.state) &&
        <button className="secondary" disabled={busy} onClick={() => window.confirm('Withdraw consent and revoke future access?') &&
          action(row, 'withdraw', {}, 'Consent withdrawn.')}>Withdraw consent</button>}
      {user.role === 'reviewer' && <div className="research-actions">
        {row.state === 'pending' && <>
          <button className="secondary" disabled={busy} onClick={() => run(async () => {
            const fixture = await call(base + '/submissions/' + row.id + '/review-material');
            setPreview({ id: row.id, fixture });
          })}>Inspect synthetic material</button>
          {preview?.id === row.id && <p>{preview.fixture.content} Purpose: {preview.fixture.purpose};
            retention: {preview.fixture.retention_days} days.</p>}
          <button className="primary" disabled={busy || preview?.id !== row.id} onClick={() => action(row, 'review', { decision: 'approve' }, 'Synthetic dataset approved.')}>
            Approve submission and grant access</button>
          <button className="secondary" disabled={busy} onClick={() => action(row, 'review', { decision: 'reject' }, 'Submission rejected.')}>Reject</button>
        </>}
        {row.state === 'approved' && <button className="secondary" disabled={busy}
          onClick={() => action(row, 'revoke', {}, 'Dataset access revoked.')}>Revoke dataset access</button>}
        {row.state === 'approved' && row.compensation?.state === 'approved' && <button className="secondary" disabled={busy}
          onClick={() => action(row, 'record-compensation', {}, 'Simulated compensation recorded.')}>Record simulated compensation</button>}
      </div>}
    </article>)}
  </section>;
}

export function Datasets() {
  const { call, run, busy } = usePortal();
  const { data, error } = useMarketplace('/datasets');
  const [open, setOpen] = useState(null);
  return <section className="panel">
    <p>Access is purpose-specific and checked again each time you open a fixture. No clinical documents are included.</p>
    <CollectionStatus data={data} error={error} empty="No approved datasets." />
    {data?.map(item => <article key={item.id} className="research-item">
      <h3>{item.title}</h3><p>{item.purpose}</p><p>Expires {new Date(item.expires_at).toLocaleString()}</p>
      <button className="secondary" disabled={!item.available || busy} onClick={() => {
        setOpen(null);
        run(async () => setOpen({ id: item.id, item: await call(base + '/datasets/' + item.id) }));
      }}>{item.available ? 'Open synthetic fixture' : 'Access unavailable'}</button>
      {open?.id === item.id && <div><button className="text-button" onClick={() => setOpen(null)}>Close fixture</button><p>{open.item.content}</p></div>}
    </article>)}
  </section>;
}

export function Compensation() {
  const { data, error } = useMarketplace('/submissions');
  const payments = data?.filter(row => row.compensation);
  return <section className="panel">
    <p>Simulation only. No payment is sent or processed.</p>
    <CollectionStatus data={payments} error={error} empty="No compensation records." />
    {payments?.map(row => <p key={row.id}>{row.requirement_title}: {row.compensation.currency} {row.compensation.amount} ({row.compensation.state})</p>)}
  </section>;
}

export function Profile() {
  const { busy, run, post } = usePortal();
  const { data, error, reload } = useMarketplace('/profile');
  if (!data) return <CollectionStatus data={data} error={error} />;
  return <section className="panel">
    <h2>{data.name}</h2><p>{data.email}</p>
    <form className="research-form" onSubmit={event => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(event.currentTarget));
      run(async () => { await post(base + '/profile', values); await reload(); }, 'Profile saved.');
    }}>
      <label>Organization<input name="organization" defaultValue={data.organization} required minLength={2} maxLength={160} /></label>
      <label>Research profile<textarea name="bio" defaultValue={data.bio} maxLength={1000} /></label>
      <button className="primary" disabled={busy}>Save profile</button>
    </form>
  </section>;
}
