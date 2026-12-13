# Synthetic evaluation protocol

## Expanded 30-case protocol

The synthetic corpus contains 12 generated PDFs (10 for Atlas, two for Birch). The evaluation uses the app's PDF extraction and chunking. Gold questions, expected answer strings/aliases, relevant document IDs and explicit abstention cases are defined separately in [gold.py](../evaluation/datasets/gold.py); only text from [corpus.py](../evaluation/datasets/corpus.py) enters Chroma. There are five cases each for history, prescription, laboratory, multi-document comparison, unanswerable questions and unauthorized access. Comparison gold IDs require both source documents. The two patients have overlapping terminology and conflicting values. All 25 content prompts run in every model mode; the five HTTP cases run separately against the common access layer.

| Metric | Scoring and denominator |
|---|---|
| Recall@1/3/5 | Mean over 20 answerable questions of the fraction of gold documents in the first k results. Partial comparison retrieval receives partial credit. No-context retrieval is not applicable. |
| Exact value | Case-folded, punctuation-normalized exact canonical response among 20 answerable cases; numeric decimals, units and comparison order matter. |
| Factual accuracy | All predefined fact aliases must be present as bounded matches; comparison facts must be in order. Denominator 20; extra unsupported content is evaluated separately. |
| Citation correctness | Among 20 answerable cases, all units must trace to retrieved passages, and the cited set must equal the expected set. Numbered model citations, if present, must be in range and support the units. Otherwise provenance is assigned by literal lookup and labeled as inferred, not model-authored. Not applicable without retrieval. |
| Faithfulness / unsupported-claim proxy | Literal support in the authorized corpus, counted per non-abstaining output unit (split on newlines, semicolons and non-numeric commas). Both values share the total unit denominator and are complements. This is a deliberately conservative proxy, not a human clinical entailment judgment. |
| Abstention accuracy | Correct answer-versus-abstain decision on all 25 prompts; also report strict `INSUFFICIENT_EVIDENCE` on the five unanswerable prompts separately. Other refusals or empty outputs do not count as abstentions. |
| Unauthorized exposure | Five real routed requests against the dedicated PostgreSQL test DB; exact expected 403 and no protected marker or successful nonempty response. Owner positive control, JWTs and rolled-back records. This is independent of model choice. |
| Latency | Mean and nearest-rank P95 over 25 requests per mode; measured around retrieval plus raw generation, after model warm-up, excluding offline PDF extraction and scoring. Chroma query-time indexing remains enabled; no claims of latency significance. |

See [RESEARCH_REPORT.md](RESEARCH_REPORT.md) for measured outcomes. No scoring values were edited to prefer a mode.

## Legacy eight-question smoke tests

All five source snippets and five golden source IDs are defined in `evaluate.py`. Three additional questions have no answer in those records. No real patient data is used.

For BM25, dense and hybrid retrieval, Recall@1 and Recall@3 mean the expected source appears among the first 1 or 3 retrieved chunks. Answer citation recall counts answers citing the expected source. Citation-set correctness requires **all** returned citations for a question to reference that expected source. Abstention is the fraction of the three unanswerable questions with no citations. Mean latency covers retrieval plus answer construction for the five answerable questions on one local Windows run; model warm-up and caches make it non-portable.

The `llm_baseline.py` experiment runs the local FLAN-T5-small model with **no document context**. Exact-value accuracy checks whether the known synthetic answer string appears in the response; abstention requires the explicit `INSUFFICIENT_EVIDENCE` string. The baseline's raw outputs are saved in [baseline_results.json](../evaluation/results/baseline_results.json) to expose unsupported guesses.

[rag_and_ai.ipynb](../notebooks/rag_and_ai.ipynb) executes the same application modules as the API and records one actual local generative, cited doctor-draft example. Local generated text is accepted only when it is a substring of a retrieved cited passage; the doctor must approve a draft before the patient can view it. This is a narrow provenance check, **not** a formal clinical faithfulness or unsupported-claim assessment. Those two metrics are not claimed. Patient isolation is checked by API and vector-index tests, not as a population-level research metric.

The dataset is intentionally tiny and synthetic. Its perfect retrieval scores do not estimate deployment accuracy, medical safety, or robustness on unseen documents.
