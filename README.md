# MediidPrototype

Independent, synthetic-data clinical prototype. The original MEDIID checkout is a read-only reference; this project has its own PostgreSQL database and Git history.

## Local setup (PowerShell)

Use Python 3.11, PostgreSQL 15+, Node.js, npm and `uv`. Create a fresh virtual environment on each machine; do not copy the ignored local environment.

```powershell
Copy-Item .env.example .env
py -3.11 -m venv .venv311
uv pip install --python ./.venv311/Scripts/python.exe -r requirements.txt
# Create independent mediid_prototype and mediid_prototype_test databases.
# Set DATABASE_URL, TEST_DATABASE_URL and a unique JWT_SECRET in .env.
./.venv311/Scripts/python.exe -m app.seed
./.venv311/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

The API documentation is at http://127.0.0.1:8000/docs. Uploads, Chroma vectors and Hugging Face model weights stay under ignored `data/`; do not use real patient data. The demo accounts created by `app.seed` are synthetic and printed by the seed command. Tests run only against the separately configured `mediid_prototype_test` database and reject any other database name.

`RAG_MODE=hybrid` combines local BAAI/bge-small-en-v1.5 embeddings (384 dimensions), patient-filtered Chroma cosine search, BM25 and reciprocal-rank fusion. Model weights download on first inference. Patient evidence search remains extractive. Doctor draft summaries run local `google/flan-t5-small` generation only after the evidence gate; generated text is accepted only if it appears in a cited passage, otherwise the extractive answer is retained. All clinical summaries remain drafts until a doctor approves them. The LangGraph appointment interpreter is rules-based without a provider, with an optional OpenAI-compatible LLM path that has not been executed locally.

Optional local alternative: with Ollama running, execute `ollama pull qwen2.5:0.5b`, set `LOCAL_LLM_BACKEND=ollama` and `LOCAL_LLM_MODEL=qwen2.5:0.5b` in the ignored environment file, and restart the API. The app calls only a loopback Ollama origin and retains citation matching and doctor approval. Leave hosted credentials unset to select the local backend. To return to the lightweight default, use `LOCAL_LLM_BACKEND=transformers` and `LOCAL_LLM_MODEL=google/flan-t5-small`.

The [controlled comparison](evaluation/RESEARCH_REPORT.md#controlled-model-comparison) replays the preserved rankings under one prompt. The following produce separate result files and do not overwrite the research baseline:

```powershell
./.venv311/Scripts/python.exe -m evaluation.generation_study diagnose
./.venv311/Scripts/python.exe -m evaluation.generation_study transformers
./.venv311/Scripts/python.exe -m evaluation.generation_study ollama
```

See [implementation status](IMPLEMENTATION_STATUS.md) for exact model configuration and [the walkthrough](DEMO_WALKTHROUGH.md) for a local demo. The appointment graph only interprets intent and proposes slots; booking and cancellation require explicit portal confirmation and independent backend validation.

The [expanded research report](evaluation/RESEARCH_REPORT.md) records 100 raw FLAN-T5-small generations across four modes plus five HTTP authorization attempts. The [notebook](evaluation/rag_and_ai.ipynb) reuses app modules and displays the saved results. The original extractive smoke tests and dashboard remain separate. With the existing Python 3.11 environment and dedicated test database:

```powershell
./.venv311/Scripts/python.exe -m evaluation.benchmark
./.venv311/Scripts/python.exe -m evaluation.access_check
./.venv311/Scripts/python.exe -m evaluation.build_notebook
./.venv311/Scripts/python.exe -m evaluation.run_notebook
```

Run `evaluation.benchmark --hosted` with the same Python command when a synthetic-data provider is configured via `LLM_API_KEY` and `LLM_MODEL` (optional `LLM_BASE_URL`). It writes a separate result and fails if the provider is not configured. Production dependency verification is `npm.cmd audit` followed by the frontend build.

```powershell
./.venv311/Scripts/python.exe -m pytest -q
cd frontend
npm.cmd run build
```
