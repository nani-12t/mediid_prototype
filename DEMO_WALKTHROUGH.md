# Local prototype demonstration

1. With the existing prototype PostgreSQL instance running, start the API and frontend following [README.md](README.md). Use only synthetic records.
2. Sign in as `patient@prototype.test` with `PrototypeDemo!2026`. Open Medical ID to show the QR, then upload a synthetic PDF or a synthetic scanned page under Documents. Open Evidence & summaries to query a documented value.
3. Open Appointments, choose the demo doctor, ask for morning slots and pick a suggestion. Confirm the booking in the dialog; decline a cancellation first to verify that it has no effect, then confirm it if appropriate. Retain at least one demo consultation for doctor-side review.
4. Sign in as `doctor@prototype.test` with the same demo password. Select the linked patient, search for evidence and save a draft. Inspect its source page and approve it. Switch back to the patient to verify that only the approved summary appears.
5. Use Medical history and Vitals to demonstrate clinician notes, prescriptions and observations. The doctor dashboard retains the legacy smoke-test table; present the expanded comparison using the executed [research notebook](evaluation/rag_and_ai.ipynb) and [research report](evaluation/RESEARCH_REPORT.md).
6. Call out the benchmark distinction: good retrieval did not translate into reliable raw FLAN-T5-small answers. The optional hosted comparison was not run, and these are not clinical accuracy estimates.
