"""Development-set checks only; the evaluation group owns independent evaluation."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def metrics(predicted, expected):
    tp, fp, fn = (len(predicted & expected), len(predicted - expected), len(expected - predicted))
    return tp, fp, fn


def score(counts):
    tp, fp, fn = counts
    p = tp / (tp + fp) if tp + fp else 0
    r = tp / (tp + fn) if tp + fn else 0
    f = 2 * p * r / (p + r) if p + r else 0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4), "f1": round(f, 4)}


def add(target, delta):
    for i, n in enumerate(delta):
        target[i] += n


def objects(entries, fields):
    return {tuple(item.get(k) for k in fields) for item in entries}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", default=str(ROOT / "outputs/extracted_cvs"))
    args = cli.parse_args()
    labels = json.loads((ROOT / "data/metadata/cv_extraction_labels.json").read_text(encoding="utf-8"))
    # Normalize label aliases using the original handoff policy, never edit ground truth.
    aliases = json.loads((ROOT / "data/metadata/accepted_skill_forms.json").read_text(encoding="utf-8"))
    canonical = {alias.casefold(): key for key, forms in aliases.items() for alias in [key, *forms]}
    profiles = {}
    for path in sorted(Path(args.folder).glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if row['candidate_id'] in profiles:
            cli.error(f"Duplicate candidate ID: {row['candidate_id']}")
        profiles[row['candidate_id']] = row
    missing = labels.keys() - profiles.keys()
    invalid = [cid for cid in labels if cid in profiles and profiles[cid]['status'] != 'success']
    if missing or invalid:
        cli.error(f"Missing labelled profiles: {sorted(missing)}; non-success: {invalid}. Run the extraction batch first.")
    counts = {k: [0, 0, 0] for k in ("skills_raw", "skills_normalized", "education", "experience", "certifications")}
    totals = 0
    differences = []
    for cid, label in labels.items():
        profile = profiles[cid]
        expected = set(label['skills'])
        normalized = {canonical.get(s.casefold(), s) for s in expected}
        actual = set(profile['skills'])
        add(counts['skills_raw'], metrics(actual, expected))
        add(counts['skills_normalized'], metrics(actual, normalized))
        if actual != expected:
            differences.append({"candidate_id": cid, "missing_raw": sorted(expected - actual), "extra_raw": sorted(actual - expected), "missing_normalized": sorted(normalized - actual), "extra_normalized": sorted(actual - normalized)})
        for field, keys in (("education", ("degree", "institution")), ("experience", ("job_title", "company", "years"))):
            add(counts[field], metrics(objects(profile[field], keys), objects(label[field], keys)))
        add(counts['certifications'], metrics(set(profile['certifications']), set(label['certifications'])))
        totals += profile['total_experience_years'] == label['total_experience_years']
    report = {"dataset": "20 synthetic CVs used during development (not held-out)", "labelled_cvs": len(labels), "metrics_micro": {k: score(v) for k, v in counts.items()}, "total_experience_exact_matches": totals, "skill_label_differences": differences}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
