"""Streamlit entry point for the CV analysis prototype."""

import hashlib
import html
import json
from pathlib import Path
import sys

import plotly.graph_objects as go
import streamlit as st

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.adapter import analyze_candidate, parse_required_skills
from app.components.presentation import (
    build_evidence_csv,
    inject_styles,
    render_analysis_warnings,
    render_explainability_report,
    render_reference_context,
    render_skill_pills,
)
from app.mock_data import MOCK_ANALYSIS, MOCK_JOB_DESCRIPTION, MOCK_REQUIRED_SKILLS
from src.cv_parser import parse_bytes
from src.information_extraction import extract_information


st.set_page_config(page_title="CV Analysis System", page_icon="📄", layout="wide")
inject_styles()
st.markdown(
    """
    <style>
    [data-testid="stSidebar"] [data-testid="stForm"] [data-testid="InputInstructions"],
    [data-testid="stSidebar"] [data-testid="stTextArea"] [data-testid="InputInstructions"],
    [data-testid="stSidebar"] [data-testid="stTextArea"] [data-testid="stTextAreaInstructions"] {
        display: none !important;
    }
    [data-testid="stSidebar"] [data-testid="stTextInput"] [data-testid="InputInstructions"] {
        display: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def clear_analysis_state() -> None:
    for key in ("analysis_state", "analysis_triggered", "last_analyzed_inputs"):
        st.session_state.pop(key, None)


def clear_inputs() -> None:
    upload_key_counter = st.session_state.get("upload_key_counter", 0)
    input_key_counter = st.session_state.get("input_key_counter", 0)
    clear_analysis_state()
    for key in (
        "sample_job_description",
        "sample_job_title",
        "sample_job_id",
        "sample_required_skills",
        "sample_preferred_skills",
        "sample_minimum_experience",
        "sample_education_requirements",
        "sample_preferred_certifications",
        "jd_text",
        "job_title",
        "job_id",
        "skills_text",
        "preferred_skills_text",
        "minimum_experience",
        "education_requirements",
        "preferred_certifications",
        "uploaded_job_description",
        "uploaded_required_skills",
        "uploaded_preferred_skills",
        "uploaded_profile",
        "uploaded_profile_key",
        f"uploaded_cv_{upload_key_counter}",
        f"sample_job_description_{input_key_counter}",
        f"sample_job_title_{input_key_counter}",
        f"sample_job_id_{input_key_counter}",
        f"sample_required_skills_{input_key_counter}",
        f"sample_preferred_skills_{input_key_counter}",
        f"sample_minimum_experience_{input_key_counter}",
        f"sample_education_requirements_{input_key_counter}",
        f"sample_preferred_certifications_{input_key_counter}",
        f"jd_text_{input_key_counter}",
        f"job_title_{input_key_counter}",
        f"job_id_{input_key_counter}",
        f"skills_text_{input_key_counter}",
        f"preferred_skills_text_{input_key_counter}",
        f"minimum_experience_{input_key_counter}",
        f"education_requirements_{input_key_counter}",
        f"preferred_certifications_{input_key_counter}",
    ):
        st.session_state.pop(key, None)
    st.session_state["analysis_source"] = "Upload a CV"
    st.session_state["upload_key_counter"] = upload_key_counter + 1
    st.session_state["input_key_counter"] = input_key_counter + 1


st.sidebar.markdown("## Analysis setup")
st.sidebar.caption("Choose a preview source and provide role requirements.")
st.sidebar.button("Reset / clear inputs", on_click=clear_inputs, use_container_width=True)
mode = st.sidebar.radio(
    "Analysis source",
    ("Sample preview", "Upload a CV"),
    key="analysis_source",
    on_change=clear_analysis_state,
)

upload_key_counter = st.session_state.setdefault("upload_key_counter", 0)
input_key_counter = st.session_state.setdefault("input_key_counter", 0)
uploaded_file = None
validation_message = None

if mode == "Upload a CV":
    uploaded_file = st.sidebar.file_uploader(
        "Upload a CV (.pdf or .docx)",
        type=None,
        key=f"uploaded_cv_{upload_key_counter}",
        on_change=clear_analysis_state,
        help="PDF and DOCX are accepted and processed locally. Unsupported files will be rejected.",
    )
    if uploaded_file is None:
        st.sidebar.caption("Select a PDF or DOCX before analyzing.")

with st.sidebar.form("analysis_setup_form", clear_on_submit=False):
    if mode == "Sample preview":
        job_title = st.sidebar.text_input(
            "Job title",
            value="Data Analyst",
            key=f"sample_job_title_{input_key_counter}",
        )
        job_id = st.sidebar.text_input(
            "Job ID (optional)",
            value="SAMPLE-JD-001",
            key=f"sample_job_id_{input_key_counter}",
        )
        job_description = st.sidebar.text_area(
            "Job description (reference only; not passed to matchers)",
            value=MOCK_JOB_DESCRIPTION,
            height=150,
            key=f"sample_job_description_{input_key_counter}",
            help=(
                "Kept for your reference only. It is not parsed or passed to the "
                "matching or explainability backends; enter confirmed criteria below."
            ),
        )
        required_text = st.sidebar.text_area(
            "Required skills (comma-separated)",
            value=", ".join(MOCK_REQUIRED_SKILLS),
            height=68,
            key=f"sample_required_skills_{input_key_counter}",
        )
        preferred_text = st.sidebar.text_area(
            "Preferred skills (comma-separated)",
            height=68,
            key=f"sample_preferred_skills_{input_key_counter}",
        )
        minimum_experience = st.sidebar.number_input(
            "Minimum experience years (0 = none)",
            min_value=0.0,
            value=0.0,
            step=0.5,
            key=f"sample_minimum_experience_{input_key_counter}",
        )
        education_text = st.sidebar.text_area(
            "Education requirements (comma-separated)",
            height=68,
            key=f"sample_education_requirements_{input_key_counter}",
        )
        certification_text = st.sidebar.text_area(
            "Preferred certifications (comma-separated)",
            height=68,
            key=f"sample_preferred_certifications_{input_key_counter}",
        )
    else:
        job_title = st.sidebar.text_input(
            "Job title",
            placeholder="For example: Data Analyst",
            key=f"job_title_{input_key_counter}",
        )
        job_id = st.sidebar.text_input(
            "Job ID (optional)",
            placeholder="Optional reference ID",
            key=f"job_id_{input_key_counter}",
        )
        job_description = st.sidebar.text_area(
            "Job description (reference only; not passed to matchers)",
            placeholder="Paste the job description here. This prototype does not parse it.",
            height=150,
            key=f"jd_text_{input_key_counter}",
            help=(
                "Kept for your reference only. It is not parsed or passed to the "
                "matching or explainability backends; enter confirmed criteria below."
            ),
        )
        required_text = st.sidebar.text_area(
            "Required skills (comma-separated)",
            placeholder="For example: Python, SQL, Tableau",
            height=68,
            key=f"skills_text_{input_key_counter}",
        )
        preferred_text = st.sidebar.text_area(
            "Preferred skills (comma-separated)",
            placeholder="Optional; for example: Tableau, Power BI",
            height=68,
            key=f"preferred_skills_text_{input_key_counter}",
        )
        minimum_experience = st.sidebar.number_input(
            "Minimum experience years (0 = none)",
            min_value=0.0,
            value=0.0,
            step=0.5,
            key=f"minimum_experience_{input_key_counter}",
        )
        education_text = st.sidebar.text_area(
            "Education requirements (comma-separated)",
            placeholder="Optional; enter confirmed requirements",
            height=68,
            key=f"education_requirements_{input_key_counter}",
        )
        certification_text = st.sidebar.text_area(
            "Preferred certifications (comma-separated)",
            placeholder="Optional; enter confirmed preferences",
            height=68,
            key=f"preferred_certifications_{input_key_counter}",
        )
    analyze_clicked = st.form_submit_button(
        "Analyze CV",
        type="primary",
        use_container_width=True,
        disabled=mode == "Upload a CV" and uploaded_file is None,
    )

if analyze_clicked and mode == "Upload a CV" and uploaded_file is None:
    st.sidebar.warning("Upload a PDF or DOCX before analyzing.")
elif analyze_clicked:
    profile = None
    candidate_summary = None
    upload_filename = None

    if mode == "Sample preview":
        profile = MOCK_ANALYSIS["profile"]
        candidate_summary = MOCK_ANALYSIS["candidate_summary"]
        data_label = "Mock/sample evidence (illustrative)"
    else:
        data_label = "Extracted CV evidence"
        if uploaded_file is None:
            validation_message = "Please upload a PDF or DOCX before analyzing."
        else:
            upload_filename = uploaded_file.name
            suffix = Path(upload_filename).suffix.lower()
            if suffix not in {".pdf", ".docx"}:
                validation_message = "Unsupported file type. Please choose a PDF or DOCX file."
            else:
                file_bytes = uploaded_file.getvalue()
                if not file_bytes:
                    validation_message = (
                        "This file is empty. Please choose a non-empty PDF or DOCX file."
                    )
                elif len(file_bytes) > 10 * 1024 * 1024:
                    validation_message = (
                        "This file is larger than the parser's 10 MB limit. "
                        "Please choose a smaller file."
                    )
                else:
                    profile_key = hashlib.sha256(
                        upload_filename.encode("utf-8") + b"\0" + file_bytes
                    ).hexdigest()
                    if st.session_state.get("uploaded_profile_key") != profile_key:
                        parsed = parse_bytes(file_bytes, upload_filename)
                        st.session_state["uploaded_profile"] = extract_information(parsed)
                        st.session_state["uploaded_profile_key"] = profile_key
                    profile = st.session_state["uploaded_profile"]
                    experience = profile.get("experience") or []
                    education = profile.get("education") or []
                    years = profile.get("total_experience_years")
                    years_evidence = profile.get("total_experience_evidence") or []
                    candidate_summary = {
                        "Candidate": profile.get("candidate_id") or "N/A",
                        "Role": experience[0].get("job_title") if experience else "N/A",
                        "Experience": (
                            f"{years:g} years"
                            if years is not None and years_evidence
                            else "N/A"
                        ),
                        "Education": education[0].get("degree") if education else "N/A",
                        "Location": "N/A",
                        "Certifications": (
                            ", ".join(profile.get("certifications") or []) or "N/A"
                        ),
                    }

    analyzed_inputs = {
        "mode": mode,
        "job_title": job_title,
        "job_id": job_id,
        "job_description": job_description,
        "required_skills": required_text,
        "preferred_skills": preferred_text,
        "minimum_experience_years": minimum_experience,
        "education_requirements": education_text,
        "preferred_certifications": certification_text,
        "cv_filename": upload_filename,
    }
    st.session_state["analysis_triggered"] = True
    st.session_state["last_analyzed_inputs"] = analyzed_inputs
    st.session_state["analysis_state"] = {
        "mode": mode,
        "profile": profile,
        "candidate_summary": candidate_summary,
        "data_label": data_label,
        "validation_message": validation_message,
        "inputs": analyzed_inputs,
    }

analysis_state = st.session_state.get("analysis_state")
if analysis_state and analysis_state["mode"] != mode:
    analysis_state = None

profile = analysis_state.get("profile") if analysis_state else None
candidate_summary = analysis_state.get("candidate_summary") if analysis_state else None
data_label = analysis_state.get("data_label") if analysis_state else None
validation_message = (
    analysis_state.get("validation_message") if analysis_state else None
)
if analysis_state:
    job_title = analysis_state["inputs"]["job_title"]
    job_id = analysis_state["inputs"]["job_id"]
    required_text = analysis_state["inputs"]["required_skills"]
    preferred_text = analysis_state["inputs"]["preferred_skills"]
    minimum_experience = analysis_state["inputs"]["minimum_experience_years"]
    education_text = analysis_state["inputs"]["education_requirements"]
    certification_text = analysis_state["inputs"]["preferred_certifications"]
    job_description = analysis_state["inputs"]["job_description"]

if mode == "Sample preview":
    status_label = "Mock Sample Data"
elif analysis_state and profile is not None:
    status_label = "Uploaded CV · Local Parse"
elif validation_message:
    status_label = "Upload needs attention"
else:
    status_label = "Awaiting CV"

header_status = status_label
st.markdown(
    f"""
    <header class="dashboard-header">
      <div>
        <div class="eyebrow">GAMAGE RECRUITERS · INTERNSHIP DEMO</div>
        <h1>CV Analysis System</h1>
        <p>Evidence-based matching · No suitability score or ranking.</p>
      </div>
      <span class="status-pill">{html.escape(header_status)}</span>
    </header>
    """,
    unsafe_allow_html=True,
)

if analysis_state is None:
    st.info(
        "Complete the CV and role inputs in the sidebar, then click Analyze CV. "
        "Sample data will only appear after you analyze the sample preview."
    )
elif validation_message:
    st.warning(validation_message)
    st.info("Correct the CV upload issue in the sidebar, then click Analyze CV again.")
elif mode == "Sample preview":
    st.info("Sample data only — candidate details, evidence, and coverage below are illustrative.")
else:
    st.caption(
        f"Source file: {profile.get('source_file') or analysis_state['inputs']['cv_filename']} "
        "· Processed locally"
    )
    if profile.get("status") != "success":
        st.warning(
            profile.get("error")
            or "The file could not be parsed. Try another PDF or DOCX file."
        )
    if profile.get("warnings"):
        with st.expander("Parsing and extraction notes"):
            for warning in profile["warnings"]:
                st.write(f"- {warning}")

if profile is not None:
    required_skills = parse_required_skills(required_text)
    preferred_skills = parse_required_skills(preferred_text)
    analysis = analyze_candidate(
        profile,
        {
            "job_id": job_id.strip(),
            "job_title": job_title.strip(),
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "minimum_experience_years": (
                minimum_experience if minimum_experience > 0 else None
            ),
            "education_requirements": parse_required_skills(education_text),
            "preferred_certifications": parse_required_skills(certification_text),
        },
        required_skills,
        preferred_skills,
    )
    matching_result = analysis["matching"]
    explainability_report = analysis["explainability"]
    coverage = matching_result["coverage"]

    if mode == "Sample preview":
        candidate_items = [
            ("Candidate", candidate_summary.get("Candidate", "N/A")),
            ("Role", candidate_summary.get("Role", candidate_summary.get("Current role", "N/A"))),
            ("Experience", candidate_summary.get("Experience", "N/A")),
            ("Education", candidate_summary.get("Education", "N/A")),
            ("Location", candidate_summary.get("Location", "N/A")),
            ("Certifications", candidate_summary.get("Certifications", "N/A")),
        ]
    else:
        candidate_items = list(candidate_summary.items())

    st.markdown("### Candidate overview")
    if mode == "Sample preview":
        st.caption("Candidate summary and evidence are illustrative sample values.")
    for start in (0, 3):
        kpi_columns = st.columns(3)
        for column, (label, value) in zip(kpi_columns, candidate_items[start : start + 3]):
            with column:
                st.markdown(
                    f"""
                    <div class="kpi-card">
                      <div class="kpi-label">{html.escape(label)}</div>
                      <div class="kpi-value">{html.escape(str(value))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("### JD Matching coverage")
    st.caption(
        "Coverage reports evidenced skills against confirmed requirements. "
        "It is decision support only, not a suitability score or ranking."
    )
    st.caption(
        f"Decision mode: {explainability_report['decision_mode']} · "
        "Coverage is descriptive decision support only."
    )
    required_evidenced = matching_result["evidenced_required_skills"]
    required_gaps = matching_result["not_evidenced_required_skills"]
    preferred_evidenced = matching_result["evidenced_preferred_skills"]
    preferred_gaps = matching_result["not_evidenced_preferred_skills"]

    def coverage_label(value):
        return f"{value:.0%}" if isinstance(value, (int, float)) else str(value)

    coverage_groups = (
        (
            "Required",
            coverage["confirmed_required_count"],
            coverage["evidenced_required_count"],
            coverage["missing_required_count"],
            coverage["required_skill_coverage"],
        ),
        (
            "Preferred",
            coverage["confirmed_preferred_count"],
            coverage["evidenced_preferred_count"],
            max(
                0,
                coverage["confirmed_preferred_count"]
                - coverage["evidenced_preferred_count"],
            ),
            coverage["preferred_skill_coverage"],
        ),
    )
    coverage_columns = st.columns(2)
    for column, (label, total, evidenced_count, missing_count, value) in zip(
        coverage_columns, coverage_groups
    ):
        with column:
            st.markdown(
                f"""
                <div class="kpi-card">
                  <div class="kpi-label">{label} skill coverage</div>
                  <div class="kpi-value">{html.escape(coverage_label(value))}</div>
                  <div>{evidenced_count} evidenced · {missing_count} not evidenced · {total} confirmed</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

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
    chart_color = "#334155" if st.get_option("theme.base") != "dark" else "#e2e8f0"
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
    st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})

    skill_columns = st.columns(2)
    skill_groups = (
        (
            "Required",
            matching_result["confirmed_required_skills"],
            required_evidenced,
            required_gaps,
        ),
        (
            "Preferred",
            matching_result["confirmed_preferred_skills"],
            preferred_evidenced,
            preferred_gaps,
        ),
    )
    for column, (label, confirmed, evidenced, gaps) in zip(
        skill_columns, skill_groups
    ):
        with column:
            st.markdown(f"#### {label} skills")
            st.markdown("**Confirmed**")
            render_skill_pills(confirmed, "confirmed")
            st.markdown("**Evidence found**")
            render_skill_pills(evidenced, "matched")
            st.markdown("**Not evidenced**")
            render_skill_pills(gaps, "missing")

    st.markdown("### JD reference context")
    render_reference_context(matching_result["reference_context"], profile)
    render_analysis_warnings(
        matching_result["warnings"],
        explainability_report["warnings"],
    )

    st.markdown("### Explainability report")
    st.caption(f"Export label: {data_label}. Evidence is quoted from the CV.")
    render_explainability_report(explainability_report)

    with st.expander("Matching metadata and review notes"):
        st.json(
            {
                "candidate_id": matching_result["candidate_id"],
                "job_id": matching_result["job_id"],
                "job_title": matching_result["job_title"],
                "cv_status": matching_result["cv_status"],
                "reference_context": matching_result["reference_context"],
                "warnings": matching_result["warnings"],
                "decision_mode": coverage["decision_mode"],
            }
        )

    export_payload = {
        "data_label": data_label,
        "candidate_summary": candidate_summary,
        "matching_result": matching_result,
        "explainability_report": explainability_report,
    }
    json_content = json.dumps(export_payload, indent=2, ensure_ascii=False)
    csv_content = build_evidence_csv(export_payload)
    sample_prefix = "sample" if mode == "Sample preview" else "extracted"
    json_col, csv_col = st.columns(2)
    with json_col:
        st.download_button(
            f"Download {sample_prefix} JSON",
            data=json_content,
            file_name=f"{sample_prefix}_evidence_report.json",
            mime="application/json",
            use_container_width=True,
        )
    with csv_col:
        st.download_button(
            f"Download {sample_prefix} CSV",
            data=csv_content,
            file_name=f"{sample_prefix}_evidence_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
