"""Public Part 2 entry point: transform a Part 1 ParsedCV dict into a profile."""
from src.cv_parser.text_preprocessing import split_sections
from .skill_extractor import extract_skills
from .education_extractor import extract_education
from .experience_extractor import extract_experience
from .certification_extractor import extract_certifications


def extract_information(parsed_cv):
    """Accept parser output, preserve candidate ID and handle unsuccessful parsing.

    Skills are canonical strings for matching; evidence is kept separately.
    No ranking, hiring decision, demographic extraction or JD comparison.
    """
    status = parsed_cv.get("status", "failed")
    text = parsed_cv.get("clean_text") or ""
    profile = {
        "candidate_id": parsed_cv["candidate_id"],
        "source_file": parsed_cv.get("source_file", ""),
        "status": status,
        "error": parsed_cv.get("error"),
        "skills": [], "skill_evidence": {}, "education": [],
        "experience": [], "total_experience_years": None, "total_experience_evidence": [],
        "certifications": [], "certification_evidence": {},
        "warnings": list(parsed_cv.get("warnings") or []),
    }
    if status != "success":
        profile["warnings"].append("Extraction skipped: parser did not return success.")
        return profile
    if not text.strip():
        profile.update(status="empty", error="No cleaned text available for extraction")
        return profile
    sections = parsed_cv.get("sections") or split_sections(text)
    skills, skill_evidence = extract_skills(sections)
    education = extract_education(sections.get("education", ""))
    jobs, total, total_evidence = extract_experience(sections.get("experience", ""), sections.get("summary", ""))
    certs, cert_evidence = extract_certifications(sections.get("certifications", ""))
    profile.update(skills=skills, skill_evidence=skill_evidence, education=education,
                   experience=jobs, total_experience_years=total,
                   total_experience_evidence=total_evidence, certifications=certs,
                   certification_evidence=cert_evidence)
    if not skills:
        profile["warnings"].append("No dictionary skills evidenced in recognised sections.")
    if not education:
        profile["warnings"].append("No education entries extracted.")
    if not jobs:
        profile["warnings"].append("No work experience entries extracted; this does not prove no experience.")
    if total is None:
        profile["warnings"].append("Total experience duration could not be established.")
    if not certs:
        profile["warnings"].append("No certifications extracted.")
    return profile
