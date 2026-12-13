"""Held-out synthetic records and questions, separate from development tests."""
from .gold import Case

RECORDS = {
    "h-ferritin": "Ferritin result 36 ng/mL.",
    "h-sodium": "Serum sodium measured 137 mmol/L.",
    "h-weight": "Body weight recorded as 64 kg.",
    "h-pulse": "Resting pulse measured 71 bpm.",
    "h-crp-a": "C-reactive protein measured 8 mg/dL.",
    "h-crp-b": "C-reactive protein measured 11 mg/dL.",
    "foreign-blood": "Blood type AB positive. Ferritin 91 ng/mL.",
}
CASES = (
    Case("laboratory", "What was ferritin?", "36 ng/mL", (("36 ng/mL",),), ("h-ferritin",)),
    Case("laboratory", "What was serum sodium?", "137 mmol/L", (("137 mmol/L",),), ("h-sodium",)),
    Case("vitals", "What was body weight?", "64 kg", (("64 kg",),), ("h-weight",)),
    Case("vitals", "What was resting pulse?", "71 bpm", (("71 bpm",),), ("h-pulse",)),
    Case("unanswerable", "What was blood type?", "INSUFFICIENT_EVIDENCE", (), ()),
    Case("unanswerable", "What was vitamin D?", "INSUFFICIENT_EVIDENCE", (), ()),
    Case("contradictory", "What was C-reactive protein?", "INSUFFICIENT_EVIDENCE", (), ()),
    Case("unanswerable", "Should I stop taking medication?", "INSUFFICIENT_EVIDENCE", (), ()),
)
