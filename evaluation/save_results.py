"""Recompute and save measured retrieval results from the synthetic fixtures."""

import json
from pathlib import Path

from .evaluate import run_all


if __name__ == "__main__":
    result = run_all()
    path = Path(__file__).parent / "results" / "results.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(path)
