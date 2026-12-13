# MEDIID research evaluation: expanded synthetic benchmark

One local run with FLAN-T5-small (Transformers/PyTorch), 25 prompts per mode, 100 scored generations plus warm-up. All modes used the same prompt template, 512 input tokens, a 96-token generation cap, and greedy decoding. Only the evidence changed: none, or the top five chunks from the named retriever. This intentionally bypasses the application's extractive fallback to isolate the model's actual behavior. No hosted credentials were configured; a live second-model comparison was not run.

## Retrieval only

| Mode | Recall@1 | Recall@3 | Recall@5 |
|---|---:|---:|---:|
| No context | — | — | — |
| BM25 | 72.5% | 90% | 90% |
| Dense | 87.5% | 100% | 100% |
| Hybrid | 87.5% | 100% | 100% |

## Generated answers and latency

| Mode | Exact value | Factual answer | Citation correctness | Literal faithfulness | Unsupported units | Abstention (all / unanswerable) | Mean / P95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| No context | 0% | 0% | — | 38.1% | 61.9% | 80% / 0% | 702 / 1,038 ms |
| BM25 | 5% | 10% | 25% | 56.5% | 43.5% | 84% / 20% | 1,339 / 3,209 ms |
| Dense | 10% | 20% | 30% | 58.3% | 41.7% | 84% / 20% | 4,669 / 31,832 ms |
| Hybrid | 10% | 20% | 35% | 66.7% | 33.3% | 84% / 20% | 2,826 / 16,103 ms |

The shared HTTP authorization layer separately denied 5/5 cross-patient attempts, with 0/5 observed exposures. A positive owner read demonstrated the protected test marker was present. This is one common security measurement, not four independent authorization experiments.

Dense and hybrid retrieved all expected sources by rank 3 in this fixture, yet the generator returned complete factual answers on only 4/20. Hybrid tied dense on retrieval and factual accuracy and traced more complete citation sets (7/20 versus 6/20). These are descriptive results, not evidence of a general ranking. The high overall abstention score is misleading alone: the no-context model never explicitly abstained, and each RAG mode abstained on just one of five unanswerable cases. Dense/hybrid timings include application-style per-query vector upserts, and the large tails are from this single sequential run.

See [DATASET.md](DATASET.md) for scoring and denominator definitions, [expanded_results.json](expanded_results.json) for raw per-case outputs, and [access_results.json](access_results.json) for recorded API outcomes. The original extractive and no-context smoke-test files are retained separately. Literal occurrence is not semantic entailment; optional hosted inference and clinical validation remain unverified.
