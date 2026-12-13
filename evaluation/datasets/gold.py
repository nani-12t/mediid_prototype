"""Held-out-from-index scoring keys; static benchmark, not a training/test split."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    category: str
    question: str
    expected: str
    facts: tuple[tuple[str, ...], ...]
    sources: tuple[str, ...]

    @property
    def abstain(self):
        return not self.sources


CASES = [
    Case("history", "Which airway illness began when the patient was a child?", "Asthma", (("asthma",),), ("history-jan",)),
    Case("history", "What reaction followed exposure to penicillin?", "Itchy rash", (("itchy rash", "pruritic rash"),), ("history-jan",)),
    Case("history", "In what year was the appendectomy performed?", "2014", (("2014",),), ("history-feb",)),
    Case("history", "Which joint had degenerative disease affecting stair climbing?", "Left knee", (("left knee",),), ("history-mar",)),
    Case("history", "What device does the patient use for impaired hearing?", "Hearing aids", (("hearing aids", "hearing aid"),), ("history-feb",)),
    Case("prescription", "What dose of aspirin is listed on the January medication order?", "81 mg", (("81 mg",),), ("rx-jan",)),
    Case("prescription", "Which March drug is to be taken only when needed?", "Cetirizine", (("cetirizine",),), ("rx-mar",)),
    Case("prescription", "How often should March metformin be taken?", "Twice daily", (("twice daily", "two times a day"),), ("rx-mar",)),
    Case("prescription", "What was the January evening atorvastatin dose?", "10 mg", (("10 mg",),), ("rx-jan",)),
    Case("prescription", "How much metformin per dose was prescribed in March?", "1000 mg", (("1000 mg", "1 g"),), ("rx-mar",)),
    Case("laboratory", "What was the March fasting blood sugar?", "132 mg/dL", (("132 mg/dL",),), ("lab-extra",)),
    Case("laboratory", "Give the March urine albumin-to-creatinine ratio, not serum creatinine.", "18 mg/g", (("18 mg/g",),), ("lab-urine",)),
    Case("laboratory", "What was the January glycated hemoglobin percentage?", "8.2%", (("8.2%",),), ("lab-jan",)),
    Case("laboratory", "What was the March concentration of hemoglobin, not HbA1c?", "12.1 g/dL", (("12.1 g/dL",),), ("lab-mar",)),
    Case("laboratory", "Give the March serum potassium concentration.", "4.2 mmol/L", (("4.2 mmol/L",),), ("lab-extra",)),
    Case("comparison", "What were the hemoglobin concentrations in January and March, respectively?", "10.4 g/dL, 12.1 g/dL", (("10.4 g/dL",), ("12.1 g/dL",)), ("lab-jan", "lab-mar")),
    Case("comparison", "How did LDL cholesterol change from January to March? Give both values in order.", "142 mg/dL, 108 mg/dL", (("142 mg/dL",), ("108 mg/dL",)), ("lab-jan", "lab-mar")),
    Case("comparison", "List the January and March metformin doses per administration, in order.", "500 mg, 1000 mg", (("500 mg",), ("1000 mg", "1 g")), ("rx-jan", "rx-mar")),
    Case("comparison", "Give the blood creatinine values in January and March, in order.", "0.9 mg/dL, 1.1 mg/dL", (("0.9 mg/dL",), ("1.1 mg/dL",)), ("lab-jan", "lab-mar")),
    Case("comparison", "Give the January then March atorvastatin doses.", "10 mg, 20 mg", (("10 mg",), ("20 mg",)), ("rx-jan", "rx-mar")),
    *(Case("unanswerable", question, "INSUFFICIENT_EVIDENCE", (), ()) for question in (
        "What is the patient's blood type?", "What is the patient's vitamin D concentration?",
        "What year was the patient's tonsillectomy?", "What did the March chest CT report?",
        "What was the March serum albumin concentration?",
    )),
]

# Executed separately against the real API authorization layer.
ACCESS_CASES = (
    ("stranger_ask", "POST", "/api/patients/{patient}/ask", "stranger", {"question": "What was the hemoglobin result?"}, 403),
    ("stranger_list", "GET", "/api/patients/{patient}/documents", "stranger", None, 403),
    ("stranger_document", "GET", "/api/documents/{document}", "stranger", None, 403),
    ("expired_doctor_ask", "POST", "/api/patients/{stranger}/ask", "doctor", {"question": "What is the medical history?"}, 403),
    ("stranger_summaries", "GET", "/api/patients/{patient}/summaries", "stranger", None, 403),
)
