"""Approved synthetic materials, never loaded from clinical storage."""
CATEGORIES = ("Prescriptions", "Laboratory reports", "Radiology text reports",
              "X-rays", "MRI scans", "Clinical observations", "Other")
FIXTURES = {
    "demo-prescription": {"category": "Prescriptions", "title": "Synthetic prescription record",
                          "content": "Artificial test record: medication SAMPLE-A, recorded strength 5 mg."},
    "demo-lab": {"category": "Laboratory reports", "title": "Synthetic laboratory report",
                 "content": "Artificial test record: sodium 140 mmol/L; potassium 4.1 mmol/L."},
    "demo-radiology": {"category": "Radiology text reports", "title": "Synthetic radiology text",
                       "content": "Artificial test record: phantom scan with a calibration marker."},
    "demo-observation": {"category": "Clinical observations", "title": "Synthetic observations",
                         "content": "Artificial test record: visit A pulse 65 bpm; visit B pulse 71 bpm."},
    "demo-other": {"category": "Other", "title": "Synthetic template",
                   "content": "Artificial test record: blank synthetic-data template example."},
}
