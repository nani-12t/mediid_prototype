"""Build the existing research notebook from shared application modules."""
from pathlib import Path

import nbformat as nbf


def build():
    notebook = nbf.v4.new_notebook()
    notebook.metadata["kernelspec"] = {"display_name": ".venv311 (3.11.15)", "language": "python", "name": "python3"}
    notebook.metadata["language_info"] = {"name": "python", "version": "3.11.15"}
    markdown = nbf.v4.new_markdown_cell
    code = nbf.v4.new_code_cell
    notebook.cells = [
        markdown("# MEDIID synthetic medical RAG benchmark\n## Model configuration"),
        code("""from pathlib import Path
import json
import sys
from dotenv import load_dotenv

root = Path.cwd()
if root.name == "notebooks":
    root = root.parent
sys.path.insert(0, str(root))
load_dotenv(root / ".env")
from app.ai import EMBEDDING_MODEL, embed, llm_configured
from evaluation.benchmark import load_chunks, local_inference
from evaluation.datasets.gold import CASES, ACCESS_CASES
print(sys.version.split()[0], EMBEDDING_MODEL, "Hosted model configured:", llm_configured())
print("Question cases:", len(CASES), "HTTP authorization cases:", len(ACCESS_CASES))"""),
        markdown("## Document processing and OCR"),
        code("""import io
from PIL import Image, ImageDraw, ImageFont
from app.documents import extract

image = Image.new("RGB", (900, 180), "white")
ImageDraw.Draw(image).text((26, 30), "Synthetic lab: Hemoglobin 11.2 g/dL",
                           font=ImageFont.load_default(size=34), fill="black")
buffer = io.BytesIO()
image.save(buffer, format="PNG")
print(extract(buffer.getvalue(), "image/png"))
print({patient: len(chunks) for patient, chunks in load_chunks().items()})"""),
        markdown("## Embedding generation"),
        code("""vector = embed(["Synthetic hemoglobin laboratory result."])[0]
print("Dimensions:", len(vector), "Squared norm:", round(sum(x*x for x in vector), 5))"""),
        markdown("## BM25 retrieval"),
        code("""from unittest.mock import patch
from uuid import uuid4
import chromadb
from app.rag import retrieve
from app.vector_store import index_chunks

corpus = load_chunks()
question = CASES[0].question
store = chromadb.EphemeralClient().create_collection(
    "notebook_" + uuid4().hex, metadata={"hnsw:space": "cosine"})
with patch("app.vector_store.collection", return_value=store):
    for patient, chunks in corpus.items():
        index_chunks(patient, chunks)

def rank(mode):
    with patch("app.vector_store.collection", return_value=store):
        return retrieve(question, corpus["atlas"], limit=5, patient_id="atlas", mode=mode)

[(round(score, 4), chunk.document_id) for score, chunk in rank("bm25")]"""),
        markdown("## Dense retrieval"),
        code('[(round(score, 4), chunk.document_id) for score, chunk in rank("dense")]'),
        markdown("## Hybrid retrieval"),
        code('[(round(score, 4), chunk.document_id) for score, chunk in rank("hybrid")]'),
        markdown("## LLM generation\nThese are raw FLAN-T5 outputs; no extractive fallback is used."),
        code("""for mode in ("no_context", "bm25", "dense", "hybrid"):
    passages = [] if mode == "no_context" else [chunk.text for _, chunk in rank(mode)]
    print(mode, repr(local_inference(question, passages)))"""),
        markdown("## Research evaluation\nLoad the recorded full experiment. Recompute it with `python -m evaluation.benchmark` and the HTTP security results with `python -m evaluation.access_check`."),
        code("""results = json.loads((root / "evaluation" / "results" / "expanded_results.json").read_text(encoding="utf-8"))
access = json.loads((root / "evaluation" / "results" / "access_results.json").read_text(encoding="utf-8"))
print({mode: {key: value for key, value in row.items() if key != "cases"}
       for mode, row in results["configurations"].items()})
print("Unauthorized exposure:", access["unauthorized_exposure_rate"], "over", access["attempts"], "attempts")"""),
        markdown("## Comparison charts"),
        code("""from IPython.display import HTML, display

rows = []
for mode, result in results["configurations"].items():
    for label, value in (
        ("Recall@5", (result["retrieval"] or {}).get("recall_at_5")),
        ("Factual accuracy", result["generation"]["factual_answer_accuracy"]),
        ("Abstention accuracy", result["generation"]["abstention_accuracy"]),
    ):
        rendered = "Not applicable" if value is None else f'<meter min="0" max="1" value="{value}"></meter> {value:.0%}'
        rows.append(f"<tr><th>{mode}</th><td>{label}</td><td>{rendered}</td></tr>")
display(HTML("<table>" + "".join(rows) + "</table>"))"""),
        markdown("## Findings and limitations\nSynthetic, single-run benchmark. Literal evidence tracing is not a semantic entailment judge; citations are not proof of clinical correctness. Access checks measure the shared API authorization layer, not model behavior. The legacy extractive results remain separate. See [the dataset protocol](../docs/DATASET.md) and [the research report](../docs/RESEARCH_REPORT.md) for metric denominators and interpretation."),
    ]
    notebook.cells.extend([
        markdown("## Generation failure analysis\nThe original full benchmark and raw outputs are unchanged. Diagnostic replay measures the exact FLAN input lengths and tests selected examples with only gold passages."),
        code("""study_dir = root / "evaluation" / "results"
diagnosis = json.loads((study_dir / "generation_diagnostics.json").read_text(encoding="utf-8"))
print(diagnosis["by_mode"])
for probe in diagnosis["gold_only_probes"]:
    print(probe)"""),
        markdown("## Model selection\nThis 8 GB Intel i3 system has integrated graphics and an existing Ollama runtime. The comparison uses the 397 MB quantized Qwen2.5 0.5B Instruct model via loopback; no hosted provider is needed. FLAN-T5-small remains the default application option."),
        markdown("## Prompt and context inspection\nThe comparison freezes one numbered-record prompt for both systems. Three out-of-corpus development smoke queries are recorded separately; the 25 existing prompts are a reused benchmark, not a blind test set."),
        code("""from evaluation.generation_study import DEV, comparison_prompt, frozen_cases

groups, _, fingerprint = frozen_cases()
case, _, ranking = groups["hybrid"][15]
print(comparison_prompt(case.question, [chunk.text for chunk in ranking]))
print("Baseline artifact SHA-256:", fingerprint)"""),
        markdown("## Stronger model inference\nRun a genuine Ollama generation on a separate development record, then exercise the application's existing evidence/citation gate."),
        code("""import os
import gc
from app.ai import embedding_model, local_generator
from evaluation.generation_study import QWEN, qwen_raw
from evaluation.evaluate import CHUNKS
from app.rag import answer

# Limit simultaneous weights on small machines before starting the Ollama runner.
embedding_model.cache_clear()
local_generator.cache_clear()
gc.collect()
qwen = os.getenv("STUDY_OLLAMA_MODEL", QWEN)
question, passages = DEV[0]
print("Raw generation:", qwen_raw(qwen, comparison_prompt(question, passages)))
with patch.dict(os.environ, {"LOCAL_LLM_BACKEND": "ollama", "LOCAL_LLM_MODEL": qwen, "LLM_API_KEY": ""}):
    draft = answer("What was the hemoglobin result?", CHUNKS,
                   {chunk.document_id: chunk.document_id + ".pdf" for chunk in CHUNKS},
                   mode="bm25", generate=True)
print("Application draft:", draft)
assert draft["generation"] == "local-llm", "Live application integration did not generate a cited draft" """),
        markdown("## Comparative research results\nThese files hold 100 scored model responses per system. Latency covers only generation with the frozen ranks; the previous report's retrieval-plus-generation latency is not directly comparable."),
        code("""comparison = {
    name: json.loads((study_dir / f"generation_{name}_results.json").read_text(encoding="utf-8"))
    for name in ("transformers", "ollama")
}
assert all(run["baseline_sha256"] == fingerprint for run in comparison.values())
for system, run in comparison.items():
    for mode, data in run["configurations"].items():
        print(system, mode, data["generation"], "mean/p95 ms:",
              data["mean_latency_ms"], data["p95_latency_ms"], data["failure_split"])"""),
        markdown("## Failure cases"),
        code("""for system, run in comparison.items():
    wrong = [row for row in run["configurations"]["hybrid"]["cases"]
             if (row["expected_abstention"] and not row["abstained"])
             or (not row["expected_abstention"] and not row["factual"])]
    print(system, "hybrid failures:", len(wrong))
    for row in wrong[:4]:
        print(row["question"], "expected:", row["expected_answer"], "generated:", repr(row["response"]))"""),
        markdown("## Research conclusions and limitations\nSee [the research report](../docs/RESEARCH_REPORT.md#controlled-model-comparison) for measured comparisons and attribution. This is a single CPU run with a reused synthetic benchmark and literal—not clinical—faithfulness scoring. Model, quantization, tokenizer, and serving stack differ; the study does not isolate model weights alone."),
    ])
    notebook.cells.extend([
        markdown("## Held-out evidence validation\nEight new synthetic questions are not used for prompt tuning. Raw FLAN and Qwen responses are distinguished from validated outputs and labeled fallbacks."),
        code("""heldout = json.loads((study_dir / "heldout_validation_results.json").read_text(encoding="utf-8"))
print("Isolation:", heldout["patient_isolation"])
for mode, metrics in heldout["modes"].items():
    print(mode, metrics["retrieval"], metrics["generation"],
          {"mean_ms": metrics["mean_latency_ms"], "p95_ms": metrics["p95_latency_ms"]})"""),
        code("""from evaluation.datasets.heldout import RECORDS
from evaluation.evaluate import ExampleChunk

conflicting = [ExampleChunk(key, key, 1, 1, text)
               for key, text in RECORDS.items() if key.startswith("h-crp-")]
decision = answer("What was C-reactive protein?", conflicting,
                  {chunk.id: chunk.id + ".pdf" for chunk in conflicting}, mode="bm25", generate=True)
assert not decision["citations"]
print("Contradictory evidence:", decision["answer"])"""),
    ])
    path = Path(__file__).resolve().parents[1] / "notebooks" / "rag_and_ai.ipynb"
    nbf.write(notebook, path)
    return path


if __name__ == "__main__":
    print(build())
