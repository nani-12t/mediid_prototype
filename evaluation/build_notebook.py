"""Build the experiment notebook from the same modules used by the API."""

from pathlib import Path

import nbformat as nbf


def build():
    notebook = nbf.v4.new_notebook()
    notebook.metadata["kernelspec"] = {"display_name": ".venv311 (3.11.15)", "language": "python", "name": "python3"}
    notebook.metadata["language_info"] = {"name": "python", "version": "3.11.15"}
    notebook.cells = [
        nbf.v4.new_markdown_cell("# MEDIID synthetic medical RAG experiments\nThis notebook executes the application embedding, retrieval, and citation modules. All records are synthetic. The optional API LLM is not used unless explicitly configured."),
        nbf.v4.new_code_cell("from pathlib import Path\nimport sys\nroot = Path.cwd()\nif root.name == 'evaluation': root = root.parent\nsys.path.insert(0, str(root))\nfrom dotenv import load_dotenv\nload_dotenv(root / '.env')\nfrom app.ai import EMBEDDING_MODEL, embed, llm_configured\nfrom app.rag import answer, retrieve\nfrom evaluation.evaluate import CHUNKS, CASES, UNANSWERABLE, run_all\nprint('model:', EMBEDDING_MODEL, 'LLM configured:', llm_configured())"),
        nbf.v4.new_code_cell("vector = embed(['Synthetic hemoglobin laboratory result.'])[0]\nassert len(vector) == 384\nprint('Local embedding inference dimensions:', len(vector))"),
        nbf.v4.new_code_cell("results = run_all()\nresults"),
        nbf.v4.new_code_cell("names = {chunk.document_id: chunk.document_id + '.pdf' for chunk in CHUNKS}\nfor question, expected in CASES:\n    result = answer(question, CHUNKS, names, patient_id='synthetic-evaluation', mode='hybrid')\n    print(question, '=>', result['answer'], '| source:', [c['document_id'] for c in result['citations']])"),
        nbf.v4.new_code_cell("for question in UNANSWERABLE:\n    result = answer(question, CHUNKS, names, patient_id='synthetic-evaluation', mode='hybrid')\n    print(question, '=>', result['answer'])"),
        nbf.v4.new_code_cell("from app.ai import local_llm_configured\nif local_llm_configured():\n    draft = answer('What was the hemoglobin result?', CHUNKS, names, patient_id='synthetic-evaluation', mode='hybrid', generate=True)\n    print('Doctor draft generation:', draft['generation'], draft['answer'], draft['citations'])\nelse:\n    print('Local generative model not configured')"),
        nbf.v4.new_code_cell("from pathlib import Path\nimport json\nbaseline_path = root / 'evaluation' / 'baseline_results.json'\nif baseline_path.exists():\n    baseline = json.loads(baseline_path.read_text())\n    print('No-context local LLM baseline exact-value rate:', baseline['answerable_exact_value_rate'])\n    print('No-context unanswerable abstention rate:', baseline['unanswerable_abstention_rate'])\nelse:\n    print('No-context baseline not yet executed')"),
    ]
    path = Path(__file__).with_name("rag_and_ai.ipynb")
    nbf.write(notebook, path)
    return path


if __name__ == "__main__":
    print(build())
