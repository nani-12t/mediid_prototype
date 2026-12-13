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

## Online consultation and marketplace adaptation

Original MEDIID reference commit: ff1a2f04a3d1f9edc642c97b8700c77d22df2155. No original code files were copied. The adaptations below reuse workflow ideas only:

| Original reference | Prototype adaptation |
|---|---|
| frontend/src/pages/patient/VideoConsult.jsx, backend/models/ConsultationSession.js | Doctor/specialty display and consultation concept. Prototype joins require the booked parties and time window; no original mock doctors, external imagery, or video implementation reused. |
| frontend/src/pages/buyer/Dashboard.jsx, frontend/src/components/common/BuyerLayout.jsx | Separate researcher navigation and real record counts via the current PortalLayout and database-backed lists. |
| frontend/src/pages/buyer/PostRequirement.jsx, frontend/src/pages/buyer/ViewSubmissions.jsx | Draft requirements, sample categories, and review workflows via FastAPI and SQLAlchemy rather than the legacy Buyer API. |
| frontend/src/pages/patient/Marketplace.jsx, frontend/src/pages/hospital/Marketplace.jsx | Opportunity browsing and submission states; patient upload and hospital sharing were not reused. |
| backend/models/marketplace/Buyer.js, Requirement.js, Submission.js, Message.js, backend/routes/marketplace.js | Profile, requirement and submission model concepts only. Messaging, MongoDB and legacy file handling were not ported. Independent review, owner queries, fixture-only snapshots, consent, grants and audited revocation replace the old state-update and data-sharing paths. |
