"""Execute the synthetic notebook, optionally keeping its recorded outputs unchanged."""

import argparse
from pathlib import Path

import nbformat
from nbclient import NotebookClient


def run(*, verify_only=False):
    path = Path(__file__).resolve().parents[1] / "notebooks" / "rag_and_ai.ipynb"
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(notebook, timeout=180, kernel_name="python3").execute(
        cwd=str(path.parent.parent)
    )
    if not verify_only:
        nbformat.write(notebook, path)
    return [(cell.execution_count, len(cell.outputs)) for cell in notebook.cells if cell.cell_type == "code"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Run in a fresh kernel without overwriting outputs")
    print(run(verify_only=parser.parse_args().verify))
