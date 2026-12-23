
from src.explainability.evidence import attach_evidence


def build_explainability_report(matching_result, extracted_cv):
    """
    Build a recruiter-friendly explainability report.

    Inputs:
        matching_result: Output from JD Matching module.
        extracted_cv: Original ExtractedCV JSON dictionary.

    Returns:
        JSON-serializable explanation report.
    """

    if not isinstance(matching_result, dict):
        matching_result = {}

    if not isinstance(extracted_cv, dict):
        extracted_cv = {}

    warnings = list(matching_result.get("warnings") or [])

    cv_status = matching_result.get(
        "cv_status",
        extracted_cv.get("status", "unknown")
    )

    skill_evidence = extracted_cv.get("skill_evidence", {})

    # Get skills from JD Matching output
    evidenced_required = matching_result.get(
        "evidenced_required_skills", []
    )

    not_evidenced_required = matching_result.get(
        "not_evidenced_required_skills", []
    )

    evidenced_preferred = matching_result.get(
        "evidenced_preferred_skills", []
    )

    not_evidenced_preferred = matching_result.get(
        "not_evidenced_preferred_skills", []
    )

    # Handle non-success CV status
    if cv_status != "success":
        warnings.append(
            f"CV processing was not successful. "
            f"Current status: {cv_status}. "
            "Skill evidence may not be available."
        )

    # Attach original CV evidence
    required_evidence = attach_evidence(
        evidenced_required,
        skill_evidence
    )

    preferred_evidence = attach_evidence(
        evidenced_preferred,
        skill_evidence
    )

    # Identify matched skills without available evidence
    missing_evidence_skills = [
        item["skill"]
        for item in required_evidence + preferred_evidence
        if item["evidence_status"] == "evidence_missing"
    ]

    if missing_evidence_skills:
        warnings.append(
            "CV evidence was unavailable for matched skills: "
            + ", ".join(missing_evidence_skills)
        )

    # Explicitly list skills not evidenced by JD Matching
    required_gaps = [
        {
            "skill": skill,
            "status": "not_evidenced",
            "explanation": (
                "This skill was not evidenced in the candidate's CV."
            )
        }
        for skill in not_evidenced_required
    ]

    preferred_gaps = [
        {
            "skill": skill,
            "status": "not_evidenced",
            "explanation": (
                "This preferred skill was not evidenced "
                "in the candidate's CV."
            )
        }
        for skill in not_evidenced_preferred
    ]

    # Coverage information
    coverage = matching_result.get("coverage", {})

    if not isinstance(coverage, dict):
        coverage = {}

    required_coverage = coverage.get(
        "required_skill_coverage", "N/A"
    )

    preferred_coverage = coverage.get(
        "preferred_skill_coverage", "N/A"
    )

    # Human-readable summary
    if cv_status != "success":
        summary = (
            f"Candidate CV could not be fully processed. "
            f"Current CV status: {cv_status}. "
            "Manual review is required."
        )

    elif required_coverage == "N/A":
        summary = (
            "No confirmed required skills were available "
            "for coverage calculation. "
            "Manual review is recommended."
        )

    else:
        summary = (
            f"The candidate has evidenced "
            f"{len(evidenced_required)} required skills "
            f"and has {len(not_evidenced_required)} "
            f"required skills without evidence."
        )

    if missing_evidence_skills:
        summary += (
            " Some matched skills do not have "
            "available original CV evidence."
        )

    return {
        "candidate_id": matching_result.get("candidate_id"),
        "job_id": matching_result.get("job_id"),
        "job_title": matching_result.get("job_title"),

        "cv_status": cv_status,

        "required_skills": {
            "evidenced": required_evidence,
            "not_evidenced": required_gaps
        },

        "preferred_skills": {
            "evidenced": preferred_evidence,
            "not_evidenced": preferred_gaps
        },

        "coverage": {
            "required_skill_coverage": required_coverage,
            "preferred_skill_coverage": preferred_coverage
        },

        "reference_context": matching_result.get(
            "reference_context", {}
        ),

        "summary": summary,

        "warnings": warnings,

        "decision_mode": "decision_support_only"
    }
