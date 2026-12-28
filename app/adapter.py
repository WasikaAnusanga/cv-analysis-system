"""Adapter between app inputs and the local matching/explainability APIs."""

from collections.abc import Sequence
import json
from pathlib import Path

from src.explainability import build_explainability_report
from src.matching import load_skill_dictionary, match_candidate_to_jd, normalize_skill


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SKILL_DICTIONARY_PATH = REPOSITORY_ROOT / "config" / "skills_dictionary.json"
ACCEPTED_SKILL_FORMS_PATH = (
    REPOSITORY_ROOT / "data" / "metadata" / "accepted_skill_forms.json"
)
SAMPLE_JD_DIR = REPOSITORY_ROOT / "data" / "job_descriptions"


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


def load_sample_jds(jd_dir: Path | None = None) -> list[dict]:
    """Load sample job description JSON presets sorted by job_id."""
    target_dir = jd_dir or SAMPLE_JD_DIR
    if not target_dir.exists():
        return []
    presets: list[dict] = []
    for path in sorted(target_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and (data.get("job_id") or data.get("job_title")):
            presets.append(data)
    return presets


def build_candidate_summary(profile: dict) -> dict[str, str]:
    """Build a compact display summary from an ExtractedCV profile."""
    experience = profile.get("experience") or []
    education = profile.get("education") or []
    years = profile.get("total_experience_years")
    years_evidence = profile.get("total_experience_evidence") or []
    role = experience[0].get("job_title") if experience and isinstance(experience[0], dict) else None
    degree = education[0].get("degree") if education and isinstance(education[0], dict) else None
    return {
        "Candidate": str(profile.get("candidate_id") or "N/A"),
        "Role": role or "N/A",
        "Experience": (
            f"{years:g} years"
            if years is not None and years_evidence
            else "N/A"
        ),
        "Education": degree or "N/A",
        "Location": "N/A",
        "Certifications": ", ".join(profile.get("certifications") or []) or "N/A",
    }


def analyze_candidate(
    extracted_cv: dict,
    jd: dict,
    confirmed_required_skills: Sequence[str],
    confirmed_preferred_skills: Sequence[str],
) -> dict[str, dict]:
    """Run local JD matching and build the corresponding evidence report."""
    alias_to_canonical = load_skill_dictionary(
        SKILL_DICTIONARY_PATH,
        ACCEPTED_SKILL_FORMS_PATH,
    )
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
