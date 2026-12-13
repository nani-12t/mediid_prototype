# Local setup and verification

Use Python 3.11, PostgreSQL 15 or later, Node.js 22 or 24, npm, and uv. Run these commands in PowerShell from the repository root unless stated otherwise. Use synthetic data only.

## Fresh installation

```powershell
Copy-Item .env.example .env
py -3.11 -m venv .venv311
uv pip sync --python ./.venv311/Scripts/python.exe requirements.lock
npm.cmd --prefix frontend ci
```

Do not copy the example over an existing local configuration. In the PostgreSQL instance you administer, create a dedicated role and the separate `mediid_prototype` and `mediid_prototype_test` databases owned by that role. Substitute your own local PostgreSQL port, role, password and database settings in the untracked environment file; the example uses port 55440. Configure a unique JWT secret of at least 32 characters. Keep the test database distinct: the test suite recreates its application tables, never use it for working application data.

On an existing installation, start the configured PostgreSQL service or local cluster without initializing a new one, then verify the port with PostgreSQL's `pg_isready`. If the cluster is already running, leave it running.

## Startup and demo

```powershell
# Synthetic demo database only: idempotently create missing demo accounts.
./.venv311/Scripts/python.exe -m app.seed
./.venv311/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
Set-Location frontend
npm.cmd run dev
```

The portal is at http://127.0.0.1:5173 and API health at http://127.0.0.1:8000/api/health. Seeded synthetic accounts: `patient@prototype.test`, `doctor@prototype.test`, `researcher@prototype.test`, and `reviewer@prototype.test`, all with `PrototypeDemo!2026`. See [the demo walkthrough](DEMO_WALKTHROUGH.md).

## Models and notebook

BGE and FLAN weights are fetched on first use and cached locally. To use Qwen, start Ollama, run `ollama pull qwen2.5:0.5b`, set the local backend to `ollama` and the local model to `qwen2.5:0.5b`, and restart the API. The loopback Origin is configurable; the default is http://127.0.0.1:11434. Keep hosted credentials unset when testing local inference. For FLAN, restore the `transformers` backend and `google/flan-t5-small`. The [environment template](../.env.example) lists the supported options.

```powershell
./.venv311/Scripts/python.exe -m pytest -q
uv pip check --python ./.venv311/Scripts/python.exe
npm.cmd --prefix frontend run build
./.venv311/Scripts/python.exe -m evaluation.run_notebook --verify
```

The [notebook](../notebooks/rag_and_ai.ipynb) executes from a clean kernel, uses both models, and reads the saved benchmark results. Verify mode does not overwrite its recorded outputs. Use the repository root as the notebook kernel's working directory, or open it directly from the notebooks directory. If an offline run cannot load the models, confirm the existing local cache paths or download the weights first.

The [research report](RESEARCH_REPORT.md) specifies the dataset and inference conditions. Benchmark commands write JSON under the [results directory](../evaluation/results/); preserve the checked-in files by running new experiments in a separate disposable working copy or choosing a distinct output filename with `evaluation.benchmark.save` before writing. To repeat the small extractive evaluation without modifying any files, run `python -c "from evaluation.evaluate import run; print(run())"` using the project virtual environment.

The GitHub workflow uses the model-free requirements-ci.lock and deselects tests marked models. It still uses real PostgreSQL and packaged OCR inference. Run the full local suite with the cached models to cover BGE, Chroma and FLAN. Optional scheduling intent uses APPOINTMENT_OLLAMA_MODEL; the model never executes a booking or cancellation.

For online consultation gateway settings, local research model overrides, and running the independent reviewer workflow, see [online consultation and synthetic research](RESEARCH_WORKFLOWS.md). No video credentials are required for the default authenticated demo lobby.
