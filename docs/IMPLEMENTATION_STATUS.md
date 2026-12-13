# Prototype implementation status

## Verified AI architecture

| Component | Implementation |
|---|---|
| OCR | RapidOCR via ONNX Runtime: `ch_PP-OCRv4_det_infer.onnx` (detection), `ch_ppocr_mobile_v2.0_cls_infer.onnx` (orientation), `ch_PP-OCRv4_rec_infer.onnx` (recognition). Native extraction uses pypdf; PDF pages with under 30 extracted characters are rasterized via PyMuPDF at 1.5× and OCR'd. PNG/JPEG use OCR directly. |
| Embeddings | BAAI/bge-small-en-v1.5 via Sentence Transformers, 384 dimensions, L2 normalized; queries are prefixed with “Represent this sentence for searching relevant passages: ”. |
| Vector store | Chroma persistent local index, cosine distance, converted to similarity as 1 minus distance. Dense candidates below 0.55 are excluded. |
| Chunking | Per page, 120 whitespace-delimited words, 25-word overlap, stride 95, minimum 20 characters. |
| BM25 | In-app implementation: k1=1.2, b=0.75, positive log-smoothed IDF; lowercase ASCII alphanumeric tokens, stopwords and prescription synonym normalization. Repeated query terms are not weighted. |
| Hybrid | Up to eight candidates per retriever for the standard limit, reciprocal rank fusion with k=60, ID tie-break; no cross-encoder reranker. Four results by default, five in expanded evaluation. |
| Generation | Production doctor drafts: local google/flan-t5-small via Hugging Face Transformers/PyTorch, 512 input tokens, 96 new tokens, greedy decoding. Optional OpenAI-compatible provider uses temperature 0 and a 30-second client timeout, with no explicit output token cap. Patient evidence search stays extractive. |
| Citation validation | The app gates generation on lexical support in a retrieved chunk, keeping up to three excerpts. Local generated text must occur in a selected excerpt and is assigned that passage's citation; hosted text must contain an in-range numbered citation, which is a structural check only. An unacceptable output falls back to extraction; a doctor must approve the draft before patient visibility. |
| Isolation | The API checks patient ownership or a non-cancelled consultation dated no earlier than 30 days ago, then scopes the SQL join by patient. Dense search applies Chroma's patient filter plus an SQL-derived chunk-ID allowlist. Approval rechecks active access and draft authorship. |

## Verification and limitations

- Local inference defaults to Transformers/FLAN-T5-small. An opt-in Ollama backend uses the loopback chat endpoint. Model name, local backend, context and output budgets, loopback origin, and timeout are independently configurable. Both local models use the existing citation gate and human approval; patient search and the appointment agent are unchanged.
- The new generation study uses the exact saved ranks and unchanged gold cases from `a4b8cfd`; [the controlled comparison](RESEARCH_REPORT.md#controlled-model-comparison) separates generation-only latency and failures from retrieval outcomes.

- The original architecture and Git baseline `13a35da` are preserved. The demonstration and benchmark both use synthetic data. The authorization benchmark rolls back fixtures in the existing dedicated test database.
- The optional LangGraph provider parser has automated response-validation and outage-fallback coverage through a mocked SDK; a live provider run and model comparison remain blocked by absent credentials.
- The appointment graph only suggests backend-generated slots. The UI asks for confirmation before mutation; API endpoints validate actors, doctors and slots independently. PostgreSQL prevents double booking of a doctor's active slot.
- Expanded metrics and notebook outputs are recorded separately from the legacy dashboard's smoke-test data. See [the research report](RESEARCH_REPORT.md).

## Modular architecture and stricter controls

FastAPI initialization and migrations remain in the entry point; workflow handlers and request schemas are separate. React has role-guarded routes, an authentication context and reusable API calls. Existing data models and records are retained. See [consultation access](CONSULTATION_ACCESS.md) for the additive grant policy. Generated record answers are opt-in, literal source spans are validated, and rejected generated answers are represented as labeled excerpts or explicit abstention rather than approved clinical records.

## Online consultation and synthetic research

Appointments persist an online or in-person type and use an authenticated time-gated join; live video is not configured. The separate researcher and reviewer roles support requirement review, voluntary synthetic participation, revocable dataset grants, and simulated payments. Clinical document APIs do not authorize either role.

Manual research evaluation, frozen benchmark archives, private experiment saving and background held-out reruns share the prototype retrieval and deterministic inference modules. Benchmark jobs are local to one server process; a restart does not resume them. Dataset retention bounds access, not automatic deletion of synthetic audit artifacts. See [workflow details](RESEARCH_WORKFLOWS.md).
