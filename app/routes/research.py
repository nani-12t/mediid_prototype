import json
import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user, session
from ..db import SessionLocal
from ..models import User
from ..research_evaluation import CORPUS, INFERENCE_LOCK, benchmark, evaluate
from ..research_models import ResearchExperiment
from ..research_schemas import BenchmarkInput, EvaluationInput
from .common import require_role

router = APIRouter(prefix="/api/research", tags=["research evaluation"])
DIRECTORY = Path(__file__).resolve().parents[2] / "evaluation" / "results"
ARCHIVE = (
    ("Legacy retrieval smoke test", "results.json", "5 answerable and 3 unanswerable. Extractive citations and retrieval recall."),
    ("Expanded benchmark", "expanded_results.json", "25 questions; 20 have reference answers. Separate retrieval recall and generation scores."),
    ("Controlled comparison: FLAN-T5-small", "generation_transformers_results.json", "100 generations over four configurations. Frozen rankings and literal matching."),
    ("Controlled comparison: Qwen2.5", "generation_ollama_results.json", "100 generations using the same ranked inputs and comparable inference limits."),
    ("Held-out evidence validation", "heldout_validation_results.json", "8 questions; 4 expected abstentions. Application validation may show an extract or abstain."),
    ("Patient isolation", "access_results.json", "Synthetic cross-patient access checks; not a general security guarantee."),
)


def load(filename):
    return json.loads((DIRECTORY / filename).read_text(encoding="utf-8"))


@router.get("/evaluation")
def research_evaluation(actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    baseline = load("baseline_results.json")
    return {"results": load("results.json"),
            "scope": "Five synthetic answerable and three unanswerable snippets; not clinical validation",
            "llm_baseline": f"FLAN-T5-small, no-context exact value {baseline['answerable_exact_value_rate']:.0%}, abstention {baseline['unanswerable_abstention_rate']:.0%}",
            "faithfulness": "not formally measured", "unsupported_claim_rate": "not formally measured"}


@router.get("/benchmarks")
def archive(actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    return [{"title": title, "filename": filename, "method": method, "data": load(filename)}
            for title, filename, method in ARCHIVE]


@router.get("/sources")
def sources(actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    return [{"id": chunk.document_id, "page": chunk.page, "text": chunk.text} for chunk in CORPUS]


def experiment_view(row, *, include_result=False):
    return {"id": row.id, "created_at": row.created_at, "settings": row.settings,
            "status": row.result.get("status", "completed"), **({"result": row.result} if include_result else {})}


@router.get("/experiments")
def experiments(db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    rows = db.scalars(select(ResearchExperiment).where(ResearchExperiment.owner_id == actor.id)
                      .order_by(ResearchExperiment.created_at.desc()).limit(100))
    return [experiment_view(row) for row in rows]


@router.get("/experiments/{key}")
def experiment(key: str, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    row = db.scalar(select(ResearchExperiment).where(ResearchExperiment.id == key, ResearchExperiment.owner_id == actor.id))
    if row is None:
        raise HTTPException(404, "Experiment not found")
    return experiment_view(row, include_result=True)


def acquire_inference():
    if not INFERENCE_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Another research inference or benchmark is running. Try again when it finishes.")


@router.post("/manual")
def manual(body: EvaluationInput, db: Session = Depends(session), actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    acquire_inference()
    try:
        result = evaluate(body)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        logging.getLogger(__name__).warning("Research retrieval unavailable (%s)", type(exc).__name__)
        raise HTTPException(503, "The selected research retrieval backend is unavailable") from exc
    finally:
        INFERENCE_LOCK.release()
    if body.save:
        row = ResearchExperiment(owner_id=actor.id, settings={"kind": "manual", **body.model_dump()}, result=result)
        db.add(row)
        db.commit()
        result = {**result, "experiment_id": row.id}
    return result


def execute_benchmark(key, body):
    try:
        result = benchmark(body)
        status = "completed" if all(item["completed"] == item["expected"] for item in result["summary"]) else "incomplete"
        result["status"] = status
    except Exception:
        logging.getLogger(__name__).exception("Synthetic benchmark failed")
        result = {"status": "failed", "error": "Benchmark did not complete. No missing measurements were substituted."}
    finally:
        try:
            with SessionLocal.begin() as db:
                db.get(ResearchExperiment, key).result = result
        finally:
            INFERENCE_LOCK.release()


@router.post("/benchmarks/run", status_code=202)
def new_benchmark(body: BenchmarkInput, background: BackgroundTasks, db: Session = Depends(session),
                  actor: User = Depends(current_user)):
    require_role(actor, "doctor", "researcher")
    if body.pipeline == "validated" and body.retrieval == "no_context":
        raise HTTPException(422, "Validated answers require retrieval")
    acquire_inference()
    try:
        row = ResearchExperiment(owner_id=actor.id, settings={"kind": "benchmark", **body.model_dump()},
                                 result={"status": "running"})
        db.add(row)
        db.commit()
        background.add_task(execute_benchmark, row.id, body)
    except Exception:
        INFERENCE_LOCK.release()
        raise
    return experiment_view(row)
