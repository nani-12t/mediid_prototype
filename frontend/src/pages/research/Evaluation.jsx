import React, { useEffect, useState } from 'react';
import { usePortal } from '../../context/PortalContext';
import { CollectionStatus } from './Marketplace';

const modelOptions = [['both', 'Compare both models'], ['flan', 'FLAN-T5-small'], ['qwen', 'Qwen2.5 0.5B Instruct']];
const retrievalOptions = [['bm25', 'BM25'], ['dense', 'Dense'], ['hybrid', 'Hybrid'], ['no_context', 'No-context LLM']];

function useResearchResource(path) {
  const { call } = usePortal();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    call('/research' + path).then(value => { if (live) setData(value); })
      .catch(err => { if (live) setError(err.message); });
    return () => { live = false; };
  }, [call, path]);
  return { data, error, refresh: async () => setData(await call('/research' + path)) };
}

function Settings({ comparison = false }) {
  const [retrieval, setRetrieval] = useState('bm25');
  const [pipeline, setPipeline] = useState('raw');
  return <>
    <label>Inference model<select name="model" disabled={comparison}>{modelOptions.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
    <label>Retrieval<select name="retrieval" value={retrieval} onChange={event => {
      setRetrieval(event.target.value);
      if (event.target.value === 'no_context') setPipeline('raw');
    }}>{retrievalOptions.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
    <label>Top-k passages<input name="top_k" type="number" min={1} max={5} defaultValue={4} required /></label>
    <label>Response pipeline<select name="pipeline" value={pipeline} onChange={event => setPipeline(event.target.value)}>
      <option value="raw">Raw model generation</option>
      <option value="validated" disabled={retrieval === 'no_context'}>Validated application pipeline</option>
    </select></label>
  </>;
}

function ModelResult({ row }) {
  return <article className="panel">
    <h3>{row.model}</h3>
    <p><span className="pill">{row.mode}</span> {row.backend}</p>
    {row.error ? <p role="alert">{row.error}</p> : <>
      <p>{row.answer || 'The model returned no answer text.'}</p>
      <p>Validation: {row.validation}. Abstained: {row.abstained ? 'yes' : 'no'}.
        Model invoked: {row.invoked_model ? 'yes' : 'no'}.</p>
      <p>{row.unsupported_literal_units == null ? 'Literal support not measured.' :
        'Unsupported literal units: ' + row.unsupported_literal_units + ' / ' + row.scorable_units + '.'}</p>
      {row.exact_answer_match != null && <p>Reference exact match: {row.exact_answer_match ? 'yes' : 'no'}</p>}
      {row.citations.length > 0 && <p>Citations: {row.citations.map(item => item.source + ', page ' + item.page).join('; ')}</p>}
      {row.invalid_citation_positions.length > 0 && <p>Invalid citation positions: {row.invalid_citation_positions.join(', ')}</p>}
      {row.length_capped && <p>Generation reached the output limit.</p>}
    </>}
    <p>Generation: {row.generation_ms} ms; total: {row.total_ms} ms.</p>
  </article>;
}

function Results({ result }) {
  return <section>
    <h3>{result.question}</h3>
    <p>Prompt {result.settings.prompt}; up to {result.settings.model_input_limit} input and {result.settings.max_new_tokens}
      {' '}output tokens; deterministic decoding. Retrieval: {result.retrieval_ms} ms.</p>
    {result.recall_at_k != null && <p>Reference source recall: {(result.recall_at_k * 100).toFixed(0)}%</p>}
    <div className="research-grid">{result.responses.map(row => <ModelResult key={row.backend || row.model} row={row} />)}</div>
    <details open><summary>Retrieved passages ({result.passages.length})</summary>
      {result.passages.length === 0 && <p>No evidence was supplied to the raw model.</p>}
      {result.passages.map(passage => <article className="research-item" key={passage.source}>
        <strong>{passage.source} / page {passage.page} / score {passage.score}</strong><p>{passage.text}</p>
      </article>)}
    </details>
  </section>;
}

function Manual({ comparison = false, onSaved }) {
  const { run, post, busy } = usePortal();
  const sources = useResearchResource('/sources');
  const [result, setResult] = useState(null);
  return <section className="panel">
    <h2>{comparison ? 'Model Comparison' : 'Manual Evaluation'}</h2>
    <p>{comparison
      ? 'Both models use the same ranking. Validated mode can abstain before calling either model.'
      : 'Ask a question about the synthetic corpus. Do not enter real patient information.'}</p>
    <form className="research-form" onSubmit={event => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      const values = Object.fromEntries(form);
      const payload = { ...values, model: comparison ? 'both' : values.model, top_k: Number(values.top_k),
        expected_sources: form.getAll('expected_sources'), save: form.has('save') };
      setResult(null);
      run(async () => {
        const data = await post('/research/manual', payload);
        setResult(data);
        if (data.experiment_id) await onSaved();
      });
    }}>
      <Settings comparison={comparison} />
      <label>Research question<textarea name="question" required minLength={2} maxLength={300} placeholder="What was ferritin?" /></label>
      <label>Expected answer (optional)<input name="expected_answer" maxLength={400} /></label>
      <label>Expected sources (optional)
        <select multiple name="expected_sources" size={4}>{sources.data?.map(source =>
          <option key={source.id} value={source.id}>{source.id} (page {source.page})</option>)}</select>
      </label>
      {sources.error && <p role="alert">{sources.error}</p>}
      <label className="check-label"><input type="checkbox" name="save" /> Save this synthetic experiment</label>
      <button className="primary" disabled={busy}>{busy ? 'Running inference...' : comparison ? 'Compare models' : 'Run evaluation'}</button>
    </form>
    {result && <Results result={result} />}
    <details><summary>View synthetic corpus</summary>
      {sources.data?.map(source => <p key={source.id}><strong>{source.id}:</strong> {source.text}</p>)}
    </details>
  </section>;
}

function MetricList({ values }) {
  return <dl className="research-details">
    {Object.entries(values).filter(([, value]) => value === null || typeof value === 'number').map(([key, value]) =>
      <React.Fragment key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{value ?? 'Not applicable'}</dd></React.Fragment>
    )}
  </dl>;
}

function ArchivedResult({ record }) {
  const data = record.data;
  const groups = data.configurations || data.modes ||
    (record.filename === 'results.json' ? data : {});
  return <article className="research-item">
    <h3>{record.title}</h3><p>{record.method}</p>
    <MetricList values={data} />
    {Object.entries(groups).map(([name, values]) => <details key={name}>
      <summary>{name.replaceAll('_', ' ')}</summary>
      <MetricList values={values} />
      {values.retrieval && <><h4>Retrieval</h4><MetricList values={values.retrieval} /></>}
      {values.generation && <><h4>Generation</h4><MetricList values={values.generation} /></>}
    </details>)}
    <details><summary>Recorded result file: {record.filename}</summary>
      <pre className="result-json">{JSON.stringify(data, null, 2)}</pre>
    </details>
  </article>;
}

function Benchmarks({ onSaved }) {
  const archive = useResearchResource('/benchmarks');
  const { post, run, busy } = usePortal();
  return <section className="panel">
    <h2>Benchmark Results</h2>
    <p>Recorded synthetic experiments. Retrieval recall is not clinical accuracy.</p>
    <CollectionStatus data={archive.data} error={archive.error} empty="No archived benchmarks." />
    {archive.data?.map(item => <ArchivedResult key={item.filename} record={item} />)}
    <h3>Run a new held-out benchmark</h3>
    <p>Runs the eight held-out questions, then saves a new private result. Historical files are not changed.</p>
    <form className="research-form" onSubmit={event => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(event.currentTarget));
      run(async () => {
        await post('/research/benchmarks/run', { ...values, top_k: Number(values.top_k) });
        await onSaved();
      }, 'Benchmark submitted. Refresh saved experiments to see its status.');
    }}>
      <Settings /><button className="primary" disabled={busy}>Run and save benchmark</button>
    </form>
  </section>;
}

export default function Evaluation() {
  const [tab, setTab] = useState('manual');
  const [selected, setSelected] = useState(null);
  const { call, run, busy } = usePortal();
  const experiments = useResearchResource('/experiments');
  const tabs = [['manual', 'Manual Evaluation'], ['comparison', 'Model Comparison'], ['benchmarks', 'Benchmark Results']];
  return <>
    <div className="research-actions" aria-label="Research sections">
      {tabs.map(([value, label]) => <button key={value} className={tab === value ? 'primary' : 'secondary'}
        aria-pressed={tab === value} onClick={() => setTab(value)}>{label}</button>)}
    </div>
    {tab === 'benchmarks' ? <Benchmarks onSaved={experiments.refresh} /> :
      <Manual key={tab} comparison={tab === 'comparison'} onSaved={experiments.refresh} />}
    <section className="panel">
      <h3>Saved experiments</h3>
      <button className="secondary" disabled={busy} onClick={() => run(experiments.refresh)}>Refresh experiments</button>
      <CollectionStatus data={experiments.data} error={experiments.error} empty="No saved experiments." />
      {experiments.data?.map(row => <div className="list-row" key={row.id}>
        <span>{row.settings.kind} - {row.settings.retrieval} - {new Date(row.created_at).toLocaleString()} ({row.status})</span>
        <button className="secondary" disabled={busy} onClick={() => run(async () =>
          setSelected(await call('/research/experiments/' + row.id))
        )}>Open result</button>
      </div>)}
      {selected && <details open><summary>Experiment {selected.id}</summary>
        {selected.settings.kind === 'manual' ? <Results result={selected.result} /> :
          <pre className="result-json">{JSON.stringify(selected.result, null, 2)}</pre>}
      </details>}
    </section>
  </>;
}
