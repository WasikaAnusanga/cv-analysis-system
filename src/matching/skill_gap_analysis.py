from __future__ import annotations

from typing import Any

from src.matching.jd_parser import parse_jd_requirements
from src.matching.scoring import build_coverage_summary
from src.matching.similarity import match_skill_sets


def match_candidate_to_jd(
    extracted_cv: dict[str, Any],
    jd: dict[str, Any],
    alias_to_canonical: dict[str, str],
    confirmed_required_skills: list[str] | None = None,
    confirmed_preferred_skills: list[str] | None = None,
) -> dict[str, Any]:
    """Match an ExtractedCV payload against confirmed JD requirements.

    Enforces guardrails: no auto-rejection, no ranking/suitability score,
    and no use of sensitive attributes.
    """
    jd_parsed = parse_jd_requirements(
        jd=jd,
        alias_to_canonical=alias_to_canonical,
        confirmed_required_skills=confirmed_required_skills,
        confirmed_preferred_skills=confirmed_preferred_skills,
    )

    candidate_id = str(extracted_cv.get("candidate_id", ""))
    cv_status = extracted_cv.get("status", "unknown")
    warnings = list(jd_parsed["warnings"]) + list(extracted_cv.get("warnings", []))

    if cv_status != "success":
        warnings.append(f"CV status is '{cv_status}'; matching skipped.")
        req_skills = jd_parsed["confirmed_required_skills"]
        pref_skills = jd_parsed["confirmed_preferred_skills"]
        return {
            "candidate_id": candidate_id,
            "job_id": jd_parsed["job_id"],
            "job_title": jd_parsed["job_title"],
            "cv_status": cv_status,
            "confirmed_required_skills": req_skills,
            "evidenced_required_skills": [],
            "not_evidenced_required_skills": req_skills,
            "confirmed_preferred_skills": pref_skills,
            "evidenced_preferred_skills": [],
            "not_evidenced_preferred_skills": pref_skills,
            "coverage": build_coverage_summary([], req_skills, [], pref_skills),
            "reference_context": {
                "minimum_experience_years": jd_parsed["minimum_experience_years"],
                "cv_total_experience_years": extracted_cv.get("total_experience_years"),
                "education_requirements": jd_parsed["education_requirements"],
                "preferred_certifications": jd_parsed["preferred_certifications"],
            },
            "warnings": warnings,
        }

    cv_skills = list(extracted_cv.get("skills", []))
    req_evidenced, req_missing = match_skill_sets(
        jd_parsed["confirmed_required_skills"],
        cv_skills,
        alias_to_canonical,
    )
    pref_evidenced, pref_missing = match_skill_sets(
        jd_parsed["confirmed_preferred_skills"],
        cv_skills,
        alias_to_canonical,
    )

    return {
        "candidate_id": candidate_id,
        "job_id": jd_parsed["job_id"],
        "job_title": jd_parsed["job_title"],
        "cv_status": cv_status,
        "confirmed_required_skills": jd_parsed["confirmed_required_skills"],
        "evidenced_required_skills": req_evidenced,
        "not_evidenced_required_skills": req_missing,
        "confirmed_preferred_skills": jd_parsed["confirmed_preferred_skills"],
        "evidenced_preferred_skills": pref_evidenced,
        "not_evidenced_preferred_skills": pref_missing,
        "coverage": build_coverage_summary(
            req_evidenced,
            jd_parsed["confirmed_required_skills"],
            pref_evidenced,
            jd_parsed["confirmed_preferred_skills"],
        ),
        "reference_context": {
            "minimum_experience_years": jd_parsed["minimum_experience_years"],
            "cv_total_experience_years": extracted_cv.get("total_experience_years"),
            "education_requirements": jd_parsed["education_requirements"],
            "preferred_certifications": jd_parsed["preferred_certifications"],
        },
        "warnings": warnings,
    }