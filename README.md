# MediidPrototype

Independent, synthetic-data clinical prototype. The original MEDIID checkout is a read-only reference; this project has its own PostgreSQL database and Git history.

## Local setup (PowerShell)

Use Python 3.11, PostgreSQL 15+, Node.js and npm. Create a fresh virtual environment on each machine; do not copy the ignored local environment.

```powershell
Copy-Item .env.example .env
py -3.11 -m venv .venv311
./.venv311/Scripts/python.exe -m pip install -r requirements.txt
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

The API documentation is at http://127.0.0.1:8000/docs. Uploads are stored only in `UPLOAD_DIR`; do not use real patient data. The demo accounts created by `app.seed` are synthetic and printed by the seed command. The research evaluation uses synthetic fixtures only. Tests run only against the separately configured `mediid_prototype_test` database and reject any other database name.

```powershell
./.venv311/Scripts/python.exe -m pytest -q
cd frontend
npm.cmd run build
```
