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

The synthetic experiment notebook at `evaluation/rag_and_ai.ipynb` imports the application modules. Its saved outputs, `evaluation/results.json` and `evaluation/baseline_results.json` are small-fixture research checks, not clinical accuracy estimates. The no-context local LLM baseline is intentionally included to expose unsupported guesses. Rebuild and execute it with:

```powershell
./.venv311/Scripts/python.exe -m evaluation.build_notebook
./.venv311/Scripts/python.exe -m evaluation.save_results
./.venv311/Scripts/python.exe -m evaluation.llm_baseline
./.venv311/Scripts/python.exe -m evaluation.run_notebook
```

```powershell
./.venv311/Scripts/python.exe -m pytest -q
cd frontend
npm.cmd run build
```
