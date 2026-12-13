# Synthetic evaluation protocol

All five source snippets and five golden source IDs are defined in `evaluate.py`. Three additional questions have no answer in those records. No real patient data is used.

For BM25, dense and hybrid retrieval, Recall@1 and Recall@3 mean the expected source appears among the first 1 or 3 retrieved chunks. Answer citation recall counts answers citing the expected source. Citation-set correctness requires **all** returned citations for a question to reference that expected source. Abstention is the fraction of the three unanswerable questions with no citations. Mean latency covers retrieval plus answer construction for the five answerable questions on one local Windows run; model warm-up and caches make it non-portable.

The `llm_baseline.py` experiment runs the local FLAN-T5-small model with **no document context**. Exact-value accuracy checks whether the known synthetic answer string appears in the response; abstention requires the explicit `INSUFFICIENT_EVIDENCE` string. The baseline's raw outputs are saved in `baseline_results.json` to expose unsupported guesses.

`rag_and_ai.ipynb` executes the same application modules as the API and records one actual local generative, cited doctor-draft example. Local generated text is accepted only when it is a substring of a retrieved cited passage; the doctor must approve a draft before the patient can view it. This is a narrow provenance check, **not** a formal clinical faithfulness or unsupported-claim assessment. Those two metrics are not claimed. Patient isolation is checked by API and vector-index tests, not as a population-level research metric.

The dataset is intentionally tiny and synthetic. Its perfect retrieval scores do not estimate deployment accuracy, medical safety, or robustness on unseen documents.
