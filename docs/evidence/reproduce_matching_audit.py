"""Reproduce the documentation-stage synthetic CV-JD matching audit.
Run from the repository root: python docs/evidence/reproduce_matching_audit.py
Only synthetic fixtures and their labels are used; no production CVs.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The audit can also be launched with an explicit source and output folder.
SOURCE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
OUT = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))
from src.cv_parser import parse_cv
from src.information_extraction import extract_information
from src.matching import load_skill_dictionary, normalize_skill
from app.adapter import analyze_candidate

def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def metrics(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    return dict(tp=tp, fp=fp, fn=fn, precision=round(precision, 4),
                recall=round(recall, 4),
                f1=round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0)

def counts(actual, expected):
    return len(actual & expected), len(actual - expected), len(expected - actual)

def main():
    meta = SOURCE / "data/metadata"
    alias = load_skill_dictionary(SOURCE / "config/skills_dictionary.json", meta / "accepted_skill_forms.json")
    def canonical(s):
        return {normalize_skill(v, alias)[0] for v in s if v}
    profiles = {}
    candidate_roles = {}
    parser_rows = []
    for row in csv_rows(meta / "candidates.csv"):
        path = next((SOURCE / "data/sample_cvs").rglob(row["cv_file_name"]))
        parsed = parse_cv(path)
        profile = extract_information(parsed)
        profiles[row["candidate_id"]] = profile
        candidate_roles[row["candidate_id"]] = row["job_role"]
        parser_rows.append(dict(candidate_id=row["candidate_id"], file_format=row["file_format"],
                                scenario=row["scenario"], expected=row["expected_parse_status"],
                                observed=parsed["status"], extraction_status=profile["status"]))
    jds = {d["job_id"]: d for f in (SOURCE / "data/job_descriptions").glob("*.json") if (d := read_json(f))}
    aggregate = [0,0,0]; gap_aggregate = [0,0,0]; rows = []; examples = {}; evidence_total = 0; evidence_missing = 0
    for label in csv_rows(meta / "cv_jd_labels.csv"):
        cid, jid = label["candidate_id"], label["job_id"]
        profile, jd = profiles[cid], jds[jid]
        assert profile["status"] == "success"
        analysis = analyze_candidate(profile, jd, jd["required_skills"], jd["preferred_skills"])
        result, report = analysis["matching"], analysis["explainability"]
        expected = canonical(label["evidenced_required_skills"].split("|"))
        expected_gaps = canonical(label["not_evidenced_required_skills"].split("|"))
        actual = set(result["evidenced_required_skills"])
        gaps = set(result["not_evidenced_required_skills"])
        for accumulator, delta in [(aggregate, counts(actual, expected)), (gap_aggregate, counts(gaps, expected_gaps))]:
            for i,v in enumerate(delta): accumulator[i] += v
        evidence_entries = report["required_skills"]["evidenced"]
        evidence_total += len(evidence_entries)
        evidence_missing += sum(e["evidence_status"] != "evidenced" for e in evidence_entries)
        expected_coverage = round(len(expected) / (len(expected) + len(expected_gaps)), 4)
        rows.append(dict(candidate_id=cid, job_id=jid, candidate_scenario=next(r["scenario"] for r in parser_rows if r["candidate_id"]==cid),
                         pair_type="own-role" if candidate_roles[cid] == jd["job_title"] else "cross-role",
                         required_count=len(expected)+len(expected_gaps), expected_evidenced="|".join(sorted(expected)),
                         actual_evidenced="|".join(sorted(actual)), expected_not_evidenced="|".join(sorted(expected_gaps)),
                         actual_not_evidenced="|".join(sorted(gaps)), expected_coverage=expected_coverage,
                         actual_coverage=result["coverage"]["required_skill_coverage"],
                         exact_match=actual==expected and gaps==expected_gaps,
                         coverage_match=result["coverage"]["required_skill_coverage"]==expected_coverage))
        if cid in {"C001","C002","C004","C005"} and jid in {"JD001","JD002"}:
            examples[f"{cid}_{jid}"]=analysis
    summary = dict(parser_status_counts=dict(Counter(r["observed"] for r in parser_rows)),
                   parser_status_matches=sum(r["expected"]==r["observed"] for r in parser_rows), parser_files=len(parser_rows),
                   matching_pairs=len(rows), pair_types=dict(Counter(r["pair_type"] for r in rows)),
                   required_skill_metrics=metrics(*aggregate), not_evidenced_skill_metrics=metrics(*gap_aggregate),
                   exact_pair_matches=sum(r["exact_match"] for r in rows),
                   exact_coverage_matches=sum(r["coverage_match"] for r in rows),
                   matched_required_skill_evidence_items=evidence_total, evidence_items_missing=evidence_missing,
                   scope="Synthetic fixtures already used during development; not independent or held-out evaluation.")
    OUT.mkdir(parents=True,exist_ok=True)
    for name, data in [("parser_status_results.csv",parser_rows),("matching_pair_results.csv",rows)]:
        with (OUT/name).open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    for name,data in [("matching_audit_summary.json",summary),("example_analysis_results.json",examples)]:
        (OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))

if __name__ == "__main__":
    main()
