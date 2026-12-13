# Prototype component reuse manifest

The original MEDIID checkout is a read-only source reference. No original file was copied verbatim into this independent Python/FastAPI project. The following scoped concepts were inspected and adapted; the remaining original hospital, marketplace, billing, payments, Redis scheduling, and legacy portal features were deliberately excluded.

| Original MEDIID path | Prototype path | Reused function or pattern | Change and classification |
| --- | --- | --- | --- |
| `frontend/src/index.css` | `frontend/src/style.css` | Sora/DM Sans typography, navy/teal clinical visual language | Adapted palette and layout; new responsive styles, not a direct copy. |
| `frontend/src/pages/patient/Dashboard.jsx` | `frontend/src/main.jsx` | Patient overview, digital ID/QR, appointments, records navigation | Independently implemented against the prototype API; removed hospital search, marketplace, insurance, video and simulated hospital cards. |
| `frontend/src/pages/doctor/Dashboard.jsx` and `frontend/src/pages/doctor/ClinicalWorkspace.jsx` | `frontend/src/main.jsx`, `app/main.py`, `app/models.py` | Doctor patient selection, appointment view, SOAP-style encounter fields, vital signs, prescriptions | Adapted workflow with new FastAPI/SQLAlchemy persistence and reduced scope; no legacy backend toggles or Redis queue. |
| `backend/src/auth/policies/ownership.js` | `app/auth.py` | Per-request role and ownership checks | Reimplemented in Python with a limited appointment-based doctor access window. No Express policy code copied. |
| `frontend/src/utils/appointmentAvailability.js` | `app/main.py`, `app/appointment_agent.py` | Provider-side availability as the authoritative booking source | Independently implemented UTC-stored PostgreSQL slots and Asia/Kolkata display labels; the browser does not compute availability. |

No original backend module is directly reusable because the original uses JavaScript/Express/Prisma with different entities and service dependencies; importing those modules would pull in out-of-scope infrastructure. The prototype's database, authentication, OCR, AI, RAG, and evaluation modules are independent implementations.

The expanded benchmark reuses the prototype's own PDF processing, chunker, BM25, Chroma/dense ranking, rank fusion and model loader. No new original MEDIID component was copied for research or verification; corpus, gold keys and scoring are prototype-only.

The modular delivery reviewed the original AuthContext, portal layout, and dashboard paths as architectural references. No code was copied in this phase; the React pages, FastAPI routers and evidence checks reorganize or extend this prototype. Licensing is pending owner approval.
