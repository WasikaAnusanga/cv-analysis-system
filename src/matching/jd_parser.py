from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def _clean_key(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[-_/]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def load_skill_dictionary(
    primary_path: str | Path,
    fallback_path: str | Path | None = None,
) -> dict[str, str]:
    """Build a case-insensitive alias -> canonical_skill lookup."""
    alias_to_canonical: dict[str, str] = {}

    paths = [Path(primary_path)]
    if fallback_path is not None and Path(fallback_path).exists():
        paths.append(Path(fallback_path))

    for path in paths:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for canonical, aliases in raw.items():
            canonical_clean = " ".join(str(canonical).strip().split())
            if not canonical_clean:
                continue
            canonical_key = _clean_key(canonical_clean)
            alias_to_canonical.setdefault(canonical_key, canonical_clean)
            for alias in aliases or []:
                alias_clean = " ".join(str(alias).strip().split())
                if alias_clean:
                    alias_to_canonical.setdefault(_clean_key(alias_clean), canonical_clean)

    return alias_to_canonical


def normalize_skill(
    skill: str,
    alias_to_canonical: dict[str, str],
) -> tuple[str, bool]:
    """Normalize a skill string. Returns (normalized_skill, matched_in_dictionary)."""
    if not skill or not str(skill).strip():
        return "", False
    cleaned = " ".join(str(skill).strip().split())
    key = _clean_key(cleaned)
    if key in alias_to_canonical:
        return alias_to_canonical[key], True
    return cleaned, False


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        key = _clean_key(item)
        if item and key not in seen:
            seen.add(key)
            output.append(item)
    return output


def parse_jd_requirements(
    jd: dict[str, Any],
    alias_to_canonical: dict[str, str],
    confirmed_required_skills: list[str] | None = None,
    confirmed_preferred_skills: list[str] | None = None,
) -> dict[str, Any]:
    """Normalize JD skills and honor reviewer-confirmed requirement overrides."""
    raw_required = (
        confirmed_required_skills
        if confirmed_required_skills is not None
        else jd.get("required_skills", [])
    )
    raw_preferred = (
        confirmed_preferred_skills
        if confirmed_preferred_skills is not None
        else jd.get("preferred_skills", [])
    )

    warnings: list[str] = []
    required_norm: list[str] = []
    preferred_norm: list[str] = []

    for skill in raw_required:
        norm, known = normalize_skill(skill, alias_to_canonical)
        if norm:
            required_norm.append(norm)
            if not known:
                warnings.append(f"Unmapped required JD skill: {skill}")

    for skill in raw_preferred:
        norm, known = normalize_skill(skill, alias_to_canonical)
        if norm:
            preferred_norm.append(norm)
            if not known:
                warnings.append(f"Unmapped preferred JD skill: {skill}")

    return {
        "job_id": jd.get("job_id", ""),
        "job_title": jd.get("job_title", ""),
        "confirmed_required_skills": _dedupe_preserve_order(required_norm),
        "confirmed_preferred_skills": _dedupe_preserve_order(preferred_norm),
        "minimum_experience_years": jd.get("minimum_experience_years"),
        "education_requirements": list(jd.get("education_requirements", [])),
        "preferred_certifications": list(jd.get("preferred_certifications", [])),
        "warnings": warnings,
    }