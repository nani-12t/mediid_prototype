import React from 'react';
import { Link } from 'react-router-dom';
import { usePortal } from '../../context/PortalContext';
import { CollectionStatus, RequirementDetails, useMarketplace } from '../research/Marketplace';

export default function Opportunities() {
  const { busy, run, post } = usePortal();
  const opportunities = useMarketplace('/requirements');
  const catalog = useMarketplace('/catalog');
  return <section className="panel">
    <p>Participation is optional and has no effect on your medical care. You can only submit prepared synthetic material here.</p>
    <Link to="/my-submissions">My submissions</Link>
    <CollectionStatus data={opportunities.data} error={opportunities.error} empty="No approved opportunities are open." />
    {catalog.error && <p role="alert">{catalog.error}</p>}
    {opportunities.data?.map(item => {
      const fixtures = catalog.data?.fixtures.filter(fixture => item.categories.includes(fixture.category)) ?? [];
      return <article className="research-item" key={item.id}>
        <RequirementDetails item={item} />
        {fixtures.length ? <form className="research-form" onSubmit={event => {
          event.preventDefault();
          const form = event.currentTarget;
          const values = new FormData(form);
          run(async () => {
            await post('/marketplace/requirements/' + item.id + '/submit', { fixture_key: values.get('fixture'), consent: true });
            form.reset();
          }, 'Synthetic material submitted for independent review.');
        }}>
          <label>Choose synthetic material<select name="fixture" required defaultValue="">
            <option value="" disabled>Select a fixture</option>
            {fixtures.map(fixture => <option value={fixture.key} key={fixture.key}>{fixture.title}</option>)}
          </select></label>
          <label className="check-label"><input type="checkbox" required />
            I consent to review and access to this fixture for the stated purpose and retention period only.
          </label>
          <button className="primary" disabled={busy}>Submit for review</button>
        </form> : <p>No matching synthetic fixture is available.</p>}
      </article>;
    })}
  </section>;
}
