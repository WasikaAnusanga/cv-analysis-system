"""Theme-aware presentation, visualisation, and export helpers for the dashboard."""

import csv
import html
from io import StringIO
from typing import Any

import plotly.graph_objects as go
import streamlit as st


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        main[data-testid="stMain"] .block-container {
            padding-top: 2.75rem;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            padding-top: 0;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] h2 {
            margin-top: 0;
        }
        .dashboard-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.25rem;
            padding: 1.35rem 1.5rem;
            margin: 0 0 1.4rem;
            border: 1px solid rgba(128, 128, 128, 0.24);
            border-radius: 16px;
            background: var(--secondary-background-color, rgba(128, 128, 128, 0.08));
        }
        .dashboard-header h1 {
            margin: 0.15rem 0 0.25rem;
            font-size: clamp(1.45rem, 3vw, 2rem);
            letter-spacing: -0.035em;
        }
        .dashboard-header p {
            margin: 0;
            color: var(--text-color, inherit);
            opacity: 0.74;
            font-size: 0.92rem;
        }
        .eyebrow {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.13em;
            opacity: 0.62;
        }
        .status-pill, .skill-pill, .evidence-tag, .section-tag {
            display: inline-flex;
            align-items: center;
            width: fit-content;
            border: 1px solid rgba(128, 128, 128, 0.28);
            border-radius: 999px;
            color: var(--text-color, inherit);
            font-size: 0.78rem;
            font-weight: 650;
            line-height: 1.25;
        }
        .status-pill {
            padding: 0.48rem 0.8rem;
            background: rgba(36, 132, 108, 0.12);
            border-color: rgba(36, 132, 108, 0.38);
            white-space: nowrap;
        }
        .kpi-card {
            min-height: 86px;
            box-sizing: border-box;
            padding: 0.95rem 1rem;
            margin-bottom: 0.75rem;
            border: 1px solid rgba(128, 128, 128, 0.24);
            border-radius: 13px;
            background: var(--secondary-background-color, rgba(128, 128, 128, 0.06));
        }
        .kpi-label {
            margin-bottom: 0.45rem;
            font-size: 0.74rem;
            font-weight: 650;
            opacity: 0.68;
            text-transform: uppercase;
            letter-spacing: 0.045em;
        }
        .kpi-value {
            font-size: 1.08rem;
            font-weight: 700;
            line-height: 1.3;
            overflow-wrap: anywhere;
        }
        .coverage-placeholder {
            display: grid;
            align-content: center;
            min-height: 165px;
            padding: 1rem 1.2rem;
            border: 1px dashed rgba(128, 128, 128, 0.38);
            border-radius: 13px;
            opacity: 0.75;
        }
        .coverage-placeholder strong {
            font-size: 1.6rem;
        }
        .pill-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin: 0.45rem 0 1rem;
        }
        .skill-pill, .evidence-tag, .section-tag {
            padding: 0.38rem 0.68rem;
        }
        .skill-pill.matched, .evidence-tag {
            background: rgba(33, 133, 111, 0.12);
            border-color: rgba(33, 133, 111, 0.38);
        }
        .skill-pill.missing {
            background: rgba(211, 154, 54, 0.13);
            border-color: rgba(211, 154, 54, 0.4);
        }
        .skill-pill.confirmed {
            background: rgba(83, 112, 171, 0.13);
            border-color: rgba(83, 112, 171, 0.38);
        }
        .skill-pill.neutral, .section-tag {
            background: rgba(128, 128, 128, 0.1);
        }
        .evidence-card {
            padding: 0.95rem 1rem;
            margin: 0.5rem 0 0.7rem;
            border: 1px solid rgba(128, 128, 128, 0.24);
            border-left: 3px solid rgba(33, 133, 111, 0.7);
            border-radius: 12px;
            background: var(--secondary-background-color, rgba(128, 128, 128, 0.06));
        }
        .evidence-meta {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.42rem;
            margin-bottom: 0.65rem;
        }
        .evidence-quote {
            margin: 0;
            line-height: 1.55;
            opacity: 0.9;
        }
        @media (max-width: 640px) {
            .dashboard-header {
                align-items: flex-start;
                flex-direction: column;
                padding: 1.1rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_skill_pills(skills: list[str], tone: str) -> None:
    """Render safe HTML skill badges, showing N/A when the list is empty."""
    if tone not in {"matched", "missing", "confirmed"}:
        raise ValueError(f"Unsupported skill badge tone: {tone}")
    values = skills or ["N/A"]
    badge_tone = tone if skills else "neutral"
    badges = "".join(
        f'<span class="skill-pill {badge_tone}">{html.escape(skill)}</span>'
        for skill in values
    )
    st.markdown(f'<div class="pill-row">{badges}</div>', unsafe_allow_html=True)


def render_evidence_card(skill: str, section: str, quote: str) -> None:
    """Render one escaped evidence quote as a compact card."""
    st.markdown(
        f"""
        <article class="evidence-card">
          <div class="evidence-meta">
            <span class="evidence-tag">{html.escape(skill)}</span>
            <span class="section-tag">{html.escape(section or "N/A")}</span>
          </div>
          <p class="evidence-quote">“{html.escape(quote)}”</p>
        </article>
        """,
        unsafe_allow_html=True,
    )


def render_explainability_report(report: dict[str, Any]) -> None:
    """Render separate evidence and gap sections."""
    summary = report.get("summary")
    if summary:
        st.write(summary)

    required = report.get("required_skills") or {}
    preferred = report.get("preferred_skills") or {}
    sections = (
        ("Required evidence", required.get("evidenced") or [], "evidence"),
        (
            "Required not evidenced",
            required.get("not_evidenced") or [],
            "gaps",
        ),
        ("Preferred evidence", preferred.get("evidenced") or [], "evidence"),
        (
            "Preferred not evidenced",
            preferred.get("not_evidenced") or [],
            "gaps",
        ),
    )
    for label, items, section_kind in sections:
        with st.expander(f"{label} ({len(items)})", expanded=False):
            if not items:
                st.caption("None.")
                continue

            for item in items:
                skill = item.get("skill", "N/A")
                if section_kind == "evidence":
                    st.write(f"{skill} · {item.get('evidence_status', 'N/A')}")
                    evidence_items = item.get("evidence") or []
                    if evidence_items:
                        for evidence in evidence_items:
                            render_evidence_card(
                                skill,
                                evidence.get("section", "N/A"),
                                evidence.get("text", ""),
                            )
                    else:
                        st.caption("Original CV evidence is unavailable.")
                else:
                    st.write(f"{skill} · {item.get('status', 'N/A')}")
                    explanation = item.get("explanation")
                    if explanation:
                        st.write(explanation)


def render_reference_context(
    reference_context: dict[str, Any],
    extracted_cv: dict[str, Any],
) -> None:
    """Compare explicit JD reference requirements with extracted CV values."""
    minimum_years = reference_context.get("minimum_experience_years")
    cv_years = reference_context.get("cv_total_experience_years")
    experience_requirement = (
        f"At least {minimum_years:g} years"
        if isinstance(minimum_years, (int, float))
        else "No minimum specified"
    )
    experience_value = (
        f"{cv_years:g} years"
        if isinstance(cv_years, (int, float))
        else "Not established"
    )

    education_values = []
    for item in extracted_cv.get("education") or []:
        if isinstance(item, dict):
            degree = item.get("degree")
            institution = item.get("institution")
            value = " — ".join(part for part in (degree, institution) if part)
            if value:
                education_values.append(value)
        elif isinstance(item, str) and item:
            education_values.append(item)

    certifications = [
        item
        for item in (extracted_cv.get("certifications") or [])
        if isinstance(item, str) and item
    ]
    education_requirements = reference_context.get("education_requirements") or []
    preferred_certifications = reference_context.get("preferred_certifications") or []

    st.table(
        [
            {
                "Reference requirement": "Minimum experience",
                "JD reference": experience_requirement,
                "Extracted CV": experience_value,
            },
            {
                "Reference requirement": "Education",
                "JD reference": ", ".join(education_requirements)
                if education_requirements
                else "Not specified",
                "Extracted CV": ", ".join(education_values)
                if education_values
                else "No education extracted",
            },
            {
                "Reference requirement": "Preferred certifications",
                "JD reference": ", ".join(preferred_certifications)
                if preferred_certifications
                else "Not specified",
                "Extracted CV": ", ".join(certifications)
                if certifications
                else "No certifications extracted",
            },
        ]
    )
    st.caption(
        "CV values reflect extraction only; they do not verify qualifications "
        "or establish that a requirement is met."
    )


def render_analysis_warnings(
    matching_warnings: list[str],
    explainability_warnings: list[str],
) -> None:
    """Keep all matching and explainability warnings in one compact expander."""
    warnings = [
        ("Matching", warning) for warning in matching_warnings
    ] + [
        ("Explainability", warning) for warning in explainability_warnings
    ]

    with st.expander(f"Warnings ({len(warnings)})", expanded=False):
        if warnings:
            for source, warning in warnings:
                st.text(f"{source}: {warning}")
        else:
            st.caption("No matching or explainability warnings.")


def _write_payload_rows(
    writer: Any,
    payload: dict[str, Any],
    include_source_file: bool = False,
) -> None:
    """Write row-per-evidence CSV entries for a single analyzed candidate payload."""
    matching = payload["matching_result"]
    report = payload["explainability_report"]
    matching_coverage = matching.get("coverage") or {}
    source_file = payload.get("source_file") or "N/A"
    wrote_row = False

    def make_row(
        skill_type: str,
        skill: str,
        evidence_status: str,
        section: str,
        excerpt: str,
        explanation: str,
        coverage_value: Any,
    ) -> list[Any]:
        row: list[Any] = [
            payload["data_label"],
            matching.get("candidate_id") or "N/A",
        ]
        if include_source_file:
            row.append(source_file)
        row.extend(
            [
                matching.get("job_id") or "N/A",
                matching.get("job_title") or "N/A",
                matching.get("cv_status") or "N/A",
                skill_type,
                skill,
                evidence_status,
                section,
                excerpt,
                explanation,
                coverage_value,
                matching_coverage.get("decision_mode", "N/A"),
            ]
        )
        return row

    for skill_type, coverage_key in (
        ("required", "required_skill_coverage"),
        ("preferred", "preferred_skill_coverage"),
    ):
        skill_group = report.get(f"{skill_type}_skills") or {}
        coverage_value = matching_coverage.get(coverage_key, "N/A")
        for item in skill_group.get("evidenced") or []:
            evidence_items = item.get("evidence") or []
            if not evidence_items:
                evidence_items = [{"section": "", "text": ""}]
            for evidence in evidence_items:
                writer.writerow(
                    make_row(
                        skill_type,
                        item.get("skill", "N/A"),
                        item.get("evidence_status", "N/A"),
                        evidence.get("section", ""),
                        evidence.get("text", ""),
                        "",
                        coverage_value,
                    )
                )
                wrote_row = True
        for gap in skill_group.get("not_evidenced") or []:
            writer.writerow(
                make_row(
                    skill_type,
                    gap.get("skill", "N/A"),
                    gap.get("status", "N/A"),
                    "",
                    "",
                    gap.get("explanation", ""),
                    coverage_value,
                )
            )
            wrote_row = True

    if not wrote_row:
        writer.writerow(
            make_row(
                "N/A",
                "N/A",
                "N/A",
                "",
                "",
                "",
                "N/A",
            )
        )


def build_evidence_csv(payload: dict[str, Any]) -> str:
    """Build a row-per-evidence CSV from matching and explainability results."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "data_label",
            "candidate_id",
            "job_id",
            "job_title",
            "cv_status",
            "skill_type",
            "skill",
            "evidence_status",
            "source_section",
            "evidence_excerpt",
            "explanation",
            "coverage",
            "decision_mode",
        ]
    )
    _write_payload_rows(writer, payload, include_source_file=False)
    return output.getvalue()


def build_batch_evidence_csv(payloads: list[dict[str, Any]]) -> str:
    """Build a combined row-per-evidence CSV across multiple analyzed candidates."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "data_label",
            "candidate_id",
            "source_file",
            "job_id",
            "job_title",
            "cv_status",
            "skill_type",
            "skill",
            "evidence_status",
            "source_section",
            "evidence_excerpt",
            "explanation",
            "coverage",
            "decision_mode",
        ]
    )
    for payload in payloads:
        _write_payload_rows(writer, payload, include_source_file=True)
    return output.getvalue()


def format_coverage_percent(value: Any) -> str:
    """Format a coverage ratio as a percentage string or preserve 'N/A'."""
    return f"{value:.0%}" if isinstance(value, (int, float)) else str(value)


def build_single_skill_chart(
    required_evidenced: list[str],
    required_gaps: list[str],
    preferred_evidenced: list[str],
    preferred_gaps: list[str],
    is_dark: bool = False,
) -> go.Figure:
    """Build the single-candidate horizontal skill coverage bar chart."""
    counts = [
        len(required_evidenced),
        len(required_gaps),
        len(preferred_evidenced),
        len(preferred_gaps),
    ]
    labels = [
        "Required · evidenced",
        "Required · not evidenced",
        "Preferred · evidenced",
        "Preferred · not evidenced",
    ]
    chart_color = "#e2e8f0" if is_dark else "#334155"
    figure = go.Figure(
        go.Bar(
            x=counts,
            y=labels,
            orientation="h",
            marker=dict(color=["#21856f", "#d39a36", "#21856f", "#d39a36"]),
            text=counts,
            textposition="outside",
            cliponaxis=False,
        )
    )
    figure.update_layout(
        height=190,
        margin=dict(l=12, r=40, t=8, b=34),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=chart_color, size=11),
        showlegend=False,
        xaxis=dict(
            title="Number of skills",
            range=[0, max(1, max(counts, default=0)) * 1.3],
            dtick=1,
            showgrid=True,
            gridcolor="rgba(128, 128, 128, 0.18)",
            zeroline=False,
        ),
        yaxis=dict(title=None, autorange="reversed", showgrid=False),
    )
    return figure


def build_comparison_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build descriptive comparison rows across analyzed candidates (no ranking)."""
    rows: list[dict[str, Any]] = []
    for record in records:
        profile = record["profile"]
        summary = record["candidate_summary"]
        matching = record["matching_result"]
        coverage = matching.get("coverage") or {}
        req_total = coverage.get("confirmed_required_count", 0)
        req_ev = coverage.get("evidenced_required_count", 0)
        pref_total = coverage.get("confirmed_preferred_count", 0)
        pref_ev = coverage.get("evidenced_preferred_count", 0)
        rows.append(
            {
                "Candidate ID": matching.get("candidate_id") or summary.get("Candidate", "N/A"),
                "Source file": record.get("source_file") or profile.get("source_file") or "N/A",
                "Parse status": profile.get("status", "unknown"),
                "Role": summary.get("Role", "N/A"),
                "Experience": summary.get("Experience", "N/A"),
                "Education": summary.get("Education", "N/A"),
                "Required coverage": format_coverage_percent(
                    coverage.get("required_skill_coverage", "N/A")
                ),
                "Required evidenced": f"{req_ev} / {req_total}",
                "Preferred coverage": format_coverage_percent(
                    coverage.get("preferred_skill_coverage", "N/A")
                ),
                "Preferred evidenced": f"{pref_ev} / {pref_total}",
                "Certifications": summary.get("Certifications", "N/A"),
            }
        )
    return rows


def build_comparison_coverage_chart(
    records: list[dict[str, Any]],
    is_dark: bool = False,
) -> go.Figure:
    """Build a grouped bar chart comparing evidenced and not-evidenced skill counts."""
    chart_color = "#e2e8f0" if is_dark else "#334155"
    candidate_labels = [
        f"{rec['matching_result'].get('candidate_id') or 'N/A'}"
        for rec in records
    ]
    req_ev = [
        len(rec["matching_result"].get("evidenced_required_skills") or [])
        for rec in records
    ]
    req_gap = [
        len(rec["matching_result"].get("not_evidenced_required_skills") or [])
        for rec in records
    ]
    pref_ev = [
        len(rec["matching_result"].get("evidenced_preferred_skills") or [])
        for rec in records
    ]
    pref_gap = [
        len(rec["matching_result"].get("not_evidenced_preferred_skills") or [])
        for rec in records
    ]

    figure = go.Figure(
        data=[
            go.Bar(
                name="Required · evidenced",
                x=candidate_labels,
                y=req_ev,
                marker_color="#21856f",
                text=req_ev,
                textposition="auto",
            ),
            go.Bar(
                name="Required · not evidenced",
                x=candidate_labels,
                y=req_gap,
                marker_color="#d39a36",
                text=req_gap,
                textposition="auto",
            ),
            go.Bar(
                name="Preferred · evidenced",
                x=candidate_labels,
                y=pref_ev,
                marker_color="#3b82f6",
                text=pref_ev,
                textposition="auto",
            ),
            go.Bar(
                name="Preferred · not evidenced",
                x=candidate_labels,
                y=pref_gap,
                marker_color="#94a3b8",
                text=pref_gap,
                textposition="auto",
            ),
        ]
    )
    figure.update_layout(
        barmode="group",
        height=300,
        margin=dict(l=16, r=16, t=28, b=36),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=chart_color, size=11),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        yaxis=dict(
            title="Number of skills",
            dtick=1,
            showgrid=True,
            gridcolor="rgba(128, 128, 128, 0.18)",
            zeroline=False,
        ),
        xaxis=dict(title="Candidate ID", showgrid=False),
    )
    return figure


def build_skill_matrix_chart(
    records: list[dict[str, Any]],
    is_dark: bool = False,
) -> go.Figure | None:
    """Build a candidate-by-skill evidence matrix for confirmed JD skills."""
    if not records:
        return None
    sample_matching = records[0]["matching_result"]
    req_skills = list(sample_matching.get("confirmed_required_skills") or [])
    pref_skills = list(sample_matching.get("confirmed_preferred_skills") or [])

    skill_rows: list[tuple[str, str]] = [
        (skill, f"[Req] {skill}") for skill in req_skills
    ]
    req_cf = {s.casefold() for s in req_skills}
    for skill in pref_skills:
        if skill.casefold() not in req_cf:
            skill_rows.append((skill, f"[Pref] {skill}"))

    if not skill_rows:
        return None

    candidate_labels = [
        str(rec["matching_result"].get("candidate_id") or "N/A")
        for rec in records
    ]
    z_values: list[list[float]] = []
    hover_text: list[list[str]] = []

    for skill, label in skill_rows:
        z_row: list[float] = []
        text_row: list[str] = []
        skill_cf = skill.casefold()
        for rec in records:
            matching = rec["matching_result"]
            cid = matching.get("candidate_id") or "N/A"
            status = rec["profile"].get("status", "unknown")
            evidenced_set = {
                s.casefold()
                for s in (
                    list(matching.get("evidenced_required_skills") or [])
                    + list(matching.get("evidenced_preferred_skills") or [])
                )
            }
            if status != "success":
                z_row.append(0.5)
                text_row.append(f"{cid} · {label}: CV {status} (not matched)")
            elif skill_cf in evidenced_set:
                z_row.append(1.0)
                text_row.append(f"{cid} · {label}: Evidenced")
            else:
                z_row.append(0.0)
                text_row.append(f"{cid} · {label}: Not evidenced")
        z_values.append(z_row)
        hover_text.append(text_row)

    chart_color = "#e2e8f0" if is_dark else "#334155"
    y_labels = [label for _, label in skill_rows]
    cell_labels = [
        [
            "Evidenced" if v == 1.0 else ("Skipped" if v == 0.5 else "Not evidenced")
            for v in row
        ]
        for row in z_values
    ]
    figure = go.Figure(
        data=go.Heatmap(
            z=z_values,
            x=candidate_labels,
            y=y_labels,
            text=cell_labels,
            texttemplate="%{text}",
            hovertext=hover_text,
            hoverinfo="text",
            zmin=0.0,
            zmax=1.0,
            colorscale=[
                [0.0, "rgba(211, 154, 54, 0.28)"],
                [0.5, "rgba(148, 163, 184, 0.28)"],
                [1.0, "rgba(33, 133, 111, 0.35)"],
            ],
            showscale=False,
            xgap=2,
            ygap=2,
        )
    )
    figure.update_layout(
        height=max(200, 38 * len(skill_rows) + 70),
        margin=dict(l=16, r=16, t=16, b=36),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=chart_color, size=11),
        yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(title="Candidate ID", showgrid=False),
    )
    return figure
