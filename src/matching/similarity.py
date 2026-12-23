from __future__ import annotations

from src.matching.jd_parser import _clean_key, normalize_skill


def canonicalize_skill_list(
    skills: list[str],
    alias_to_canonical: dict[str, str],
) -> list[str]:
    """Deduplicate and canonicalize a list of skill strings while preserving order."""
    seen: set[str] = set()
    normalized: list[str] = []
    for skill in skills or []:
        canon, _ = normalize_skill(skill, alias_to_canonical)
        if not canon:
            continue
        key = _clean_key(canon)
        if key not in seen:
            seen.add(key)
            normalized.append(canon)
    return normalized


def match_skill_sets(
    confirmed_skills: list[str],
    cv_skills: list[str],
    alias_to_canonical: dict[str, str],
) -> tuple[list[str], list[str]]:
    """Compare confirmed skills against CV skills using canonicalized keys.

    Returns (evidenced_skills, not_evidenced_skills) preserving confirmed order.
    """
    cv_keys = {_clean_key(s) for s in canonicalize_skill_list(cv_skills, alias_to_canonical)}
    evidenced: list[str] = []
    not_evidenced: list[str] = []

    for skill in canonicalize_skill_list(confirmed_skills, alias_to_canonical):
        if _clean_key(skill) in cv_keys:
            evidenced.append(skill)
        else:
            not_evidenced.append(skill)

    return evidenced, not_evidenced