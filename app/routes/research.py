import json
from pathlib import Path
from fastapi import Depends
from ..auth import current_user
from ..models import User
from fastapi import APIRouter
from .common import require_role


router = APIRouter()


@router.get("/api/research/evaluation")
def research_evaluation(actor: User = Depends(current_user)):
    require_role(actor, "doctor")
    directory = Path(__file__).resolve().parents[2] / "evaluation" / "results"
    results = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    baseline = json.loads((directory / "baseline_results.json").read_text(encoding="utf-8"))
    return {"results": results, "scope": "Five synthetic answerable and three unanswerable snippets; not clinical validation", "llm_baseline": f"FLAN-T5-small, no-context exact value {baseline['answerable_exact_value_rate']:.0%}, abstention {baseline['unanswerable_abstention_rate']:.0%}", "faithfulness": "not formally measured", "unsupported_claim_rate": "not formally measured"}
