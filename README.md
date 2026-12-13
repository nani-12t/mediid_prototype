# MEDIID Prototype

MEDIID is a research prototype for managing synthetic health records and testing evidence-grounded assistance. It brings patient documents, visits and prescriptions into separate patient and doctor portals. The research question is whether retrieving the right source also improves the accuracy and provenance of a generated answer.

## Implemented workflows

- **Patient portal:** registration and sign-in, digital MEDIID with a QR code that encodes the patient identifier, document upload and evidence search, approved summaries, appointments, encounters, prescriptions, and vital-sign records.
- **Doctor portal:** consultation-scoped patient access, clinical encounters and prescriptions, vital-sign recording, and review and approval of source-cited drafts. Appointment slots are server-validated; booking and cancellation require explicit confirmation.
- **Document and research workflows:** extract text from PDFs, use OCR for scanned pages and images, retrieve patient-scoped evidence, and record synthetic evaluation results. The LangGraph appointment assistant proposes available slots; it cannot book or cancel on its own.
- **Online consultations:** Book online or in-person. Private join authorization is verified separately from the record-sharing grant; the default lobby is a demo without video.
- **Synthetic research portal:** Researchers post requirements, patients opt in with specific consent, and independent reviewers grant time-limited access to synthetic fixtures. Compensation is simulated. Manual model comparison and benchmark reruns never select a clinical patient.
- **Experimental AI:** FLAN-T5-small is the default local generator for doctor drafts, and Qwen2.5 is an opt-in alternative. Patient evidence search defaults to extraction and allows optional validated generation. Generation is not automatic clinical decision-making.

## Technology stack

| Area | Technologies |
|---|---|
| Frontend | React 18, React Router, Vite, JavaScript, HTML, CSS, Lucide React |
| Backend | Python 3.11, FastAPI feature routers, Uvicorn, Pydantic, SQLAlchemy, psycopg |
| Storage | PostgreSQL for application records, local ChromaDB for indexed passages, local uploaded files |
| Security | JWT, Argon2, role-based access; patient-activated, expiring consultation grants |
| Document processing | pypdf, PyMuPDF, Pillow, NumPy, RapidOCR, ONNX Runtime |
| AI and workflow | Sentence Transformers, PyTorch, Transformers, Ollama, LangGraph; optional OpenAI-compatible client |
| Research and development | Jupyter Notebook, ipykernel, nbclient, IPython HTML visualizations, pytest, Git, GitHub, VS Code, npm, Python virtual environments |

## Models

| Model | Type and purpose | Inference |
|---|---|---|
| BAAI/bge-small-en-v1.5 | 384-dimensional passage and query embeddings | Local Sentence Transformers / PyTorch |
| google/flan-t5-small | Default, lightweight encoder-decoder generator for doctor drafts; research baseline | Local Transformers / PyTorch |
| Qwen2.5 0.5B Instruct | Optional decoder-only generator and experimental comparison model | Local Ollama, Q4_K_M in the recorded run |
| ch_PP-OCRv4_det_infer.onnx | OCR text-region detection | Local RapidOCR / ONNX Runtime |
| ch_PP-OCRv4_rec_infer.onnx | OCR text recognition | Local RapidOCR / ONNX Runtime |
| ch_ppocr_mobile_v2.0_cls_infer.onnx | OCR text orientation classification | Local RapidOCR / ONNX Runtime |

## Architecture and medical RAG

```mermaid
flowchart LR
    UI[React patient and doctor portals] --> API[FastAPI and authorization]
    API --> DB[(PostgreSQL)]
    API --> Upload[Local files and PDF extraction or OCR]
    Upload --> Chunk[Page-aware normalized passages]
    Chunk --> DB
    DB --> RAG[Patient-scoped BM25 and dense retrieval]
    RAG --> Embed[BGE embeddings]
    Embed --> Vector[(Local ChromaDB)]
    Vector --> RAG
    RAG --> Evidence[Rank fusion and source citations]
    Evidence --> Draft[Optional local model draft]
    Draft --> Review[Doctor review and approval]
    Research[Jupyter and synthetic evaluation] -. shares modules .-> RAG
```

The API stores page-linked passages in PostgreSQL after native PDF extraction or OCR. Chunking uses **120 words with 25-word overlap**, without crossing page boundaries. The dense path indexes normalized BGE vectors on demand and ranks by cosine similarity, using a **0.55** threshold. BM25 matches lexical terms (**k1 = 1.2**, **b = 0.75**); hybrid retrieval combines both rankings using Reciprocal Rank Fusion (**k = 60**). The standard application query returns up to four ranked passages. SQL ownership checks and Chroma patient filtering limit retrieval to the authorized patient. Drafts are backed by page-level citations, and the patient sees a summary only after doctor approval.

## Research evidence

The synthetic research compares lexical, dense and hybrid retrieval separately from generated answers, using evidence IDs, factual values, citation checks and abstention cases. In the preserved benchmark, dense and hybrid achieved **100% Recall@5** on 20 answerable questions while original FLAN hybrid factual accuracy was **20%**. In the matched, frozen-ranking comparison of 200 generations, Qwen reached **55%** factual accuracy with hybrid context; neither model correctly abstained on any of the five unanswerable questions under that matched prompt. In a separate eight-question held-out check, validated Qwen answered three of four answerable items factually and abstained on all four items that required abstention. These results describe synthetic fixtures, not clinical performance.

## Project structure

| Path | Purpose |
|---|---|
| `app/` | FastAPI, data models, security, OCR, retrieval, and inference |
| `frontend/` | React patient and doctor portals |
| `notebooks/` | Executed research notebook |
| `evaluation/` | Benchmark scripts, synthetic datasets, and recorded results |
| `tests/` | Automated backend and integration tests |
| `docs/` | Setup, demonstration, implementation notes, and research |

MEDIID is a synthetic-data prototype, not a deployed healthcare platform or a tool for clinical diagnosis or treatment.

## Documentation

[Setup guide](docs/SETUP_GUIDE.md) | [Demo walkthrough](docs/DEMO_WALKTHROUGH.md) | [Implementation status](docs/IMPLEMENTATION_STATUS.md) | [Reuse manifest](docs/REUSE_MANIFEST.md) | [Dataset protocol](docs/DATASET.md) | [Research report](docs/RESEARCH_REPORT.md) | [Executed notebook](notebooks/rag_and_ai.ipynb)

[Consultation access policy](docs/CONSULTATION_ACCESS.md) | [Online consultation and synthetic research workflows](docs/RESEARCH_WORKFLOWS.md). A future booking or QR identifier does not authorize record access.

**License pending.** No open-source license has been approved by the project owner.
