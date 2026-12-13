"""Execute and persist the synthetic experiments in the configured kernel."""

from pathlib import Path

import nbformat
from nbclient import NotebookClient


def run():
    path = Path(__file__).with_name("rag_and_ai.ipynb")
    notebook = nbformat.read(path, as_version=4)
    NotebookClient(notebook, timeout=180, kernel_name="python3").execute(
        cwd=str(path.parent.parent)
    )
    nbformat.write(notebook, path)
    return [(cell.execution_count, len(cell.outputs)) for cell in notebook.cells if cell.cell_type == "code"]


if __name__ == "__main__":
    print(run())
