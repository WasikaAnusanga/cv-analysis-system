
def _normalize_skill(skill):
    """Normalize skill names for case-insensitive comparison."""
    return str(skill).strip().casefold()


def get_skill_evidence(skill, skill_evidence):
    """
    Retrieve original CV evidence for a skill.

    Returns only the original section and text.
    Does not generate or infer evidence.
    """
    if not isinstance(skill_evidence, dict):
        return []

    target = _normalize_skill(skill)

    for evidence_skill, evidence_items in skill_evidence.items():
        if _normalize_skill(evidence_skill) == target:

            if not isinstance(evidence_items, list):
                return []

            valid_evidence = []

            for item in evidence_items:
                if not isinstance(item, dict):
                    continue

                section = item.get("section")
                text = item.get("text")

                if isinstance(section, str) and isinstance(text, str):
                    if section.strip() and text.strip():
                        valid_evidence.append({
                            "section": section,
                            "text": text
                        })

            return valid_evidence

    return []


def attach_evidence(skills, skill_evidence):
    """
    Attach CV evidence to each skill returned by JD Matching.
    """
    results = []

    for skill in skills or []:
        evidence = get_skill_evidence(skill, skill_evidence)

        results.append({
            "skill": skill,
            "evidence": evidence,
            "evidence_status": (
                "evidenced" if evidence
                else "evidence_missing"
            )
        })

    return results
