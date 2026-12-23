from __future__ import annotations

import csv
import json
from pathlib import Path

from src.matching import (
    compute_skill_coverage,
    load_skill_dictionary,
    match_candidate_to_jd,
    parse_jd_requirements,
)

ROOT = Path(__file__).resolve().parents[1]
DICT_PATH = ROOT / "config" / "skills_dictionary.json"
ACCEPTED_PATH = ROOT / "data" / "metadata" / "accepted_skill_forms.json"
JD001_PATH = ROOT / "data" / "job_descriptions" / "JD001_Software_Engineer.json"
LABELS_PATH = ROOT / "data" / "metadata" / "cv_jd_labels.csv"


def _load_alias_map() -> dict[str, str]:
    return load_skill_dictionary(DICT_PATH, ACCEPTED_PATH)


def _load_jd(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_coverage_na_when_no_required_skills() -> None:
    assert compute_skill_coverage(0, 0) == "N/A"
    assert compute_skill_coverage(2, 0) == "N/A"


def test_reviewer_override_and_warnings() -> None:
    alias_map = _load_alias_map()
    jd = _load_jd(JD001_PATH)
    parsed = parse_jd_requirements(
        jd,
        alias_map,
        confirmed_required_skills=["OOP", "CustomUnmappedSkill"],
        confirmed_preferred_skills=[],
    )
    assert parsed["confirmed_required_skills"] == [
        "Object-Oriented Programming",
        "CustomUnmappedSkill",
    ]
    assert any("CustomUnmappedSkill" in w for w in parsed["warnings"])


def test_non_success_cv_skips_matching() -> None:
    alias_map = _load_alias_map()
    jd = _load_jd(JD001_PATH)
    cv = {
        "candidate_id": "C023",
        "status": "empty",
        "skills": ["Python"],
        "warnings": ["Empty document"],
    }
    result = match_candidate_to_jd(cv, jd, alias_map)
    assert result["evidenced_required_skills"] == []
    assert result["coverage"]["required_skill_coverage"] == 0.0
    assert any("empty" in w for w in result["warnings"])


def test_guardrails_no_ranking_or_suitability_keys() -> None:
    alias_map = _load_alias_map()
    jd = _load_jd(JD001_PATH)
    cv = {"candidate_id": "C001", "status": "success", "skills": ["Python"], "warnings": []}
    result = match_candidate_to_jd(cv, jd, alias_map)
    forbidden = {"score", "suitability_score", "rank", "ranking", "auto_reject", "rejected"}
    assert forbidden.isdisjoint(result.keys())
    assert forbidden.isdisjoint(result["coverage"].keys())


def test_matches_labeled_csv_subset() -> None:
    alias_map = _load_alias_map()
    jd_map = {
        "JD001": _load_jd(ROOT / "data" / "job_descriptions" / "JD001_Software_Engineer.json"),
        "JD002": _load_jd(ROOT / "data" / "job_descriptions" / "JD002_Data_Analyst.json"),
        "JD003": _load_jd(ROOT / "data" / "job_descriptions" / "JD003_Business_Analyst.json"),
        "JD004": _load_jd(ROOT / "data" / "job_descriptions" / "JD004_Data_Scientist.json"),
        "JD005": _load_jd(ROOT / "data" / "job_descriptions" / "JD005_HR_Assistant.json"),
    }

    with LABELS_PATH.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    checked = 0
    for row in rows:
        if (row["candidate_id"], row["job_id"]) not in {
            ("C001", "JD001"),
            ("C004", "JD001"),
            ("C005", "JD002"),
        }:
            continue

        evidenced = [s for s in row["evidenced_required_skills"].split("|") if s]
        missing = [s for s in row["not_evidenced_required_skills"].split("|") if s]
        cv = {
            "candidate_id": row["candidate_id"],
            "status": "success",
            "skills": evidenced,
            "warnings": [],
        }
        result = match_candidate_to_jd(cv, jd_map[row["job_id"]], alias_map)
        assert result["evidenced_required_skills"] == evidenced
        assert result["not_evidenced_required_skills"] == missing
        checked += 1

    assert checked == 3