import React from 'react';
import { usePortal } from '../../context/PortalContext';

export default function Evaluation() {
  const { research } = usePortal();

  return (<section className="panel">
    <h2>Research evaluation</h2>
    <p>{research?.scope}</p>
    <p className="muted">LLM-only baseline: {research?.llm_baseline}. Faithfulness: {research?.faithfulness}. Unsupported-claim rate: {research?.unsupported_claim_rate}.</p>{research && <div className="research-table">
    <table>
    <thead>
    <tr>
    <th>Retrieval</th>
    <th>Recall@1</th>
    <th>Recall@3</th>
    <th>Citation recall</th>
    <th>Citation correctness</th>
    <th>Abstention</th>
    <th>Mean latency</th>
    </tr>
    </thead>
    <tbody>{Object.entries(research.results).map(([mode, item]) => <tr key={mode}>
    <td>{mode}</td>
    <td>{Math.round(item.retrieval_recall_at_1 * 100)}%</td>
    <td>{Math.round(item.retrieval_recall_at_3 * 100)}%</td>
    <td>{Math.round(item.answer_citation_recall * 100)}%</td>
    <td>{Math.round(item.citation_set_correctness * 100)}%</td>
    <td>{Math.round(item.unanswerable_abstention_rate * 100)}%</td>
    <td>{item.mean_answer_latency_ms} ms</td>
    </tr>)}</tbody>
    </table>
    </div>}</section>);
}
