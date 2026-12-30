"""Shared helpers for the evaluation scripts."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evaluation" / "test_cases"
RESULTS = ROOT / "evaluation" / "results"
sys.path.insert(0, str(ROOT))  # lets the script import the project modules

from src.cv_parser import parse_cv
from src.information_extraction import extract_information


def load_cases():
    """Yield (candidate_id, expected skills, extracted profile)."""
    labels = json.loads((CASES / "labels.json").read_text(encoding="utf-8"))
    for cid, case in labels.items():
        profile = extract_information(parse_cv(CASES / case["file"]))
        yield cid, set(case["skills"]), profile


def report(name, rows):
    """Print and save micro-averaged precision, recall and F1."""
    tp = sum(len(e & p) for _, e, p in rows)
    fp = sum(len(p - e) for _, e, p in rows)
    fn = sum(len(e - p) for _, e, p in rows)
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

    result = {
        "cases": len(rows), "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        "errors": [
            {"id": i, "missed": sorted(e - p), "extra": sorted(p - e)}
            for i, e, p in rows if e != p
        ],
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
