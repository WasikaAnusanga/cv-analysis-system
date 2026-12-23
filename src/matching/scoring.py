from __future__ import annotations


def compute_skill_coverage(
    evidenced_required_count: int,
    confirmed_required_count: int,
    decimals: int = 4,
) -> float | str:
    """Compute required-skill coverage ratio (NOT a suitability or ranking score).

    Returns 'N/A' when no required skills are confirmed.
    """
    if confirmed_required_count <= 0:
        return "N/A"
    ratio = evidenced_required_count / confirmed_required_count
    return round(max(0.0, min(1.0, ratio)), decimals)


def build_coverage_summary(
    evidenced_required: list[str],
    confirmed_required: list[str],
    evidenced_preferred: list[str] | None = None,
    confirmed_preferred: list[str] | None = None,
) -> dict[str, object]:
    """Return transparent counts and coverage indicator without ranking."""
    req_confirmed_n = len(confirmed_required)
    req_evidenced_n = len(evidenced_required)

    pref_confirmed = confirmed_preferred or []
    pref_evidenced = evidenced_preferred or []

    return {
        "confirmed_required_count": req_confirmed_n,
        "evidenced_required_count": req_evidenced_n,
        "missing_required_count": max(0, req_confirmed_n - req_evidenced_n),
        "required_skill_coverage": compute_skill_coverage(req_evidenced_n, req_confirmed_n),
        "confirmed_preferred_count": len(pref_confirmed),
        "evidenced_preferred_count": len(pref_evidenced),
        "preferred_skill_coverage": compute_skill_coverage(
            len(pref_evidenced), len(pref_confirmed)
        ),
        "decision_mode": "decision_support_only",
    }