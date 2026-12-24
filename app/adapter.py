"""Adapter between app inputs and the local matching/explainability APIs."""

from collections.abc import Sequence
from pathlib import Path

from src.explainability import build_explainability_report
from src.matching import load_skill_dictionary, match_candidate_to_jd, normalize_skill


SKILL_DICTIONARY_PATH = (
    Path(__file__).resolve().parents[1] / "config" / "skills_dictionary.json"
)


def parse_required_skills(value: str) -> list[str]:
    """Split comma/newline-separated skills and preserve first-seen order."""
    skills: list[str] = []
    seen: set[str] = set()
    for item in value.replace("\n", ",").split(","):
        skill = item.strip()
        key = skill.casefold()
        if skill and key not in seen:
            skills.append(skill)
            seen.add(key)
    return skills


def analyze_candidate(
    extracted_cv: dict,
    jd: dict,
    confirmed_required_skills: Sequence[str],
    confirmed_preferred_skills: Sequence[str],
) -> dict[str, dict]:
    """Run local JD matching and build the corresponding evidence report."""
    alias_to_canonical = load_skill_dictionary(SKILL_DICTIONARY_PATH)
    matching_cv = dict(extracted_cv)

    evidence_by_canonical_skill: dict[str, list[dict[str, str]]] = {}
    for skill, evidence in (extracted_cv.get("skill_evidence") or {}).items():
        canonical_skill, _ = normalize_skill(skill, alias_to_canonical)
        if canonical_skill:
            evidence_by_canonical_skill.setdefault(canonical_skill, []).extend(evidence)

    report_cv = dict(extracted_cv)
    report_cv["skill_evidence"] = evidence_by_canonical_skill
    if "skills" not in matching_cv:
        matching_cv["skills"] = list(evidence_by_canonical_skill)

    matching_result = match_candidate_to_jd(
        matching_cv,
        jd,
        alias_to_canonical,
        confirmed_required_skills=list(confirmed_required_skills),
        confirmed_preferred_skills=list(confirmed_preferred_skills),
    )
    explainability_report = build_explainability_report(matching_result, report_cv)
    return {
        "matching": matching_result,
        "explainability": explainability_report,
    }
