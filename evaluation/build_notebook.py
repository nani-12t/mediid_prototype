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
if root.name == "evaluation":
    root = root.parent
sys.path.insert(0, str(root))
load_dotenv(root / ".env")
from app.ai import EMBEDDING_MODEL, embed, llm_configured
from evaluation.benchmark import load_chunks, local_inference
from evaluation.gold import CASES, ACCESS_CASES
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
        code("""results = json.loads((root / "evaluation" / "expanded_results.json").read_text(encoding="utf-8"))
access = json.loads((root / "evaluation" / "access_results.json").read_text(encoding="utf-8"))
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
        markdown("## Findings and limitations\nSynthetic, single-run benchmark. Literal evidence tracing is not a semantic entailment judge; citations are not proof of clinical correctness. Access checks measure the shared API authorization layer, not model behavior. The legacy extractive results remain separate. See DATASET.md and RESEARCH_REPORT.md for metric denominators and interpretation."),
    ]
    path = Path(__file__).with_name("rag_and_ai.ipynb")
    nbf.write(notebook, path)
    return path


if __name__ == "__main__":
    print(build())
