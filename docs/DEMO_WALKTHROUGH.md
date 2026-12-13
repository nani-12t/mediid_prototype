# Local prototype demonstration

1. With the existing prototype PostgreSQL instance running, start the API and frontend following [README.md](SETUP_GUIDE.md). Use only synthetic records.
2. Sign in as `patient@prototype.test` with `PrototypeDemo!2026`. Open Medical ID to show the QR, then upload a synthetic PDF or a synthetic scanned page under Documents. Open Evidence & summaries to query a documented value.
3. Open Appointments, choose the demo doctor, ask for morning slots and pick a suggestion. Confirm the booking in the dialog; decline a cancellation first to verify that it has no effect, then confirm it if appropriate. Retain at least one demo consultation for doctor-side review.
4. Sign in as `doctor@prototype.test` with the same demo password. Select the linked patient, search for evidence and save a draft. Inspect its source page and approve it. Switch back to the patient to verify that only the approved summary appears.
5. Use Medical history and Vitals to demonstrate clinician notes, prescriptions and observations. The doctor dashboard retains the legacy smoke-test table; present the expanded comparison using the executed [research notebook](../notebooks/rag_and_ai.ipynb) and [research report](RESEARCH_REPORT.md).
6. Call out the benchmark distinction: good retrieval did not translate into reliable raw FLAN-T5-small answers. The optional hosted comparison was not run, and these are not clinical accuracy estimates.

For doctor record access, use a synthetic appointment inside its booked window and choose **Share records** from the patient portal first. A future appointment intentionally leaves the doctor without record access. Use **Revoke record access** to demonstrate denial after sharing.

### Online and research demo

1. On **Appointments**, choose **Online**, select a doctor, enter a request, find available appointments, and confirm one. Join during its appointment window as the patient or assigned doctor. Without a gateway it opens the labeled demo lobby, not a video call. Medical record sharing still requires patient activation.
2. Sign in as the synthetic researcher. Save a requirement draft for laboratory reports with a future deadline, then request review. Use the separate reviewer account to approve publication.
3. As the patient, open **Research opportunities**, choose the synthetic laboratory report, read the purpose and retention period, and opt in. The reviewer can inspect the fixture and approve it. The researcher can then open only their granted dataset; the patient can withdraw in **My submissions**.
4. In **Research evaluation**, ask "What was ferritin?" using BM25. Optionally enter the expected answer and label h-ferritin. Compare both local models, inspect the returned passage, and save a run. Open **Benchmark Results** to view the archives separately.
