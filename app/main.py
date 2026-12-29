"""Streamlit entry point for the CV analysis application."""

import hashlib
import html
import json
from pathlib import Path
import sys
from typing import Any

import streamlit as st

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from app.adapter import (
    analyze_candidate,
    build_candidate_summary,
    load_sample_jds,
    parse_required_skills,
)
from app.components.presentation import (
    build_batch_evidence_csv,
    build_comparison_coverage_chart,
    build_comparison_rows,
    build_evidence_csv,
    build_single_skill_chart,
    build_skill_matrix_chart,
    format_coverage_percent,
    inject_styles,
    render_analysis_warnings,
    render_explainability_report,
    render_reference_context,
    render_skill_pills,
)
from app.mock_data import MOCK_ANALYSIS, MOCK_JOB_DESCRIPTION, MOCK_REQUIRED_SKILLS
from src.cv_parser import parse_bytes
from src.cv_parser.parser import assign_candidate_ids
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
        "uploaded_profiles_cache",
        f"jd_preset_{input_key_counter}",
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


def apply_jd_preset(presets_by_label: dict[str, dict[str, Any]], counter: int) -> None:
    """Populate sidebar JD fields when a sample JD preset is selected."""
    selected = st.session_state.get(f"jd_preset_{counter}")
    preset = presets_by_label.get(selected)
    if not preset:
        return
    st.session_state[f"job_title_{counter}"] = str(preset.get("job_title") or "")
    st.session_state[f"job_id_{counter}"] = str(preset.get("job_id") or "")
    st.session_state[f"jd_text_{counter}"] = str(preset.get("job_description") or "")
    st.session_state[f"skills_text_{counter}"] = ", ".join(
        preset.get("required_skills") or []
    )
    st.session_state[f"preferred_skills_text_{counter}"] = ", ".join(
        preset.get("preferred_skills") or []
    )
    st.session_state[f"minimum_experience_{counter}"] = float(
        preset.get("minimum_experience_years") or 0.0
    )
    st.session_state[f"education_requirements_{counter}"] = ", ".join(
        preset.get("education_requirements") or []
    )
    st.session_state[f"preferred_certifications_{counter}"] = ", ".join(
        preset.get("preferred_certifications") or []
    )
    clear_analysis_state()


def _process_uploaded_file(
    uploaded_file: Any,
    candidate_id: str,
    cache: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str | None]:
    """Validate, parse, and extract information from one uploaded CV."""
    filename = uploaded_file.name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        message = f"Unsupported file type '{suffix or 'unknown'}'. Please choose a PDF or DOCX file."
        profile = {
            "candidate_id": candidate_id,
            "source_file": filename,
            "status": "failed",
            "error": message,
            "skills": [],
            "skill_evidence": {},
            "education": [],
            "experience": [],
            "total_experience_years": None,
            "total_experience_evidence": [],
            "certifications": [],
            "certification_evidence": {},
            "warnings": [message],
        }
        return profile, message

    file_bytes = uploaded_file.getvalue()
    if not file_bytes:
        message = "This file is empty. Please choose a non-empty PDF or DOCX file."
        profile = {
            "candidate_id": candidate_id,
            "source_file": filename,
            "status": "empty",
            "error": message,
            "skills": [],
            "skill_evidence": {},
            "education": [],
            "experience": [],
            "total_experience_years": None,
            "total_experience_evidence": [],
            "certifications": [],
            "certification_evidence": {},
            "warnings": [message],
        }
        return profile, message

    if len(file_bytes) > 10 * 1024 * 1024:
        message = (
            "This file is larger than the parser's 10 MB limit. "
            "Please choose a smaller file."
        )
        profile = {
            "candidate_id": candidate_id,
            "source_file": filename,
            "status": "failed",
            "error": message,
            "skills": [],
            "skill_evidence": {},
            "education": [],
            "experience": [],
            "total_experience_years": None,
            "total_experience_evidence": [],
            "certifications": [],
            "certification_evidence": {},
            "warnings": [message],
        }
        return profile, message

    cache_key = hashlib.sha256(
        candidate_id.encode("utf-8") + b"\0" + filename.encode("utf-8") + b"\0" + file_bytes
    ).hexdigest()
    if cache_key not in cache:
        parsed = parse_bytes(file_bytes, filename, candidate_id=candidate_id)
        cache[cache_key] = extract_information(parsed)
    return cache[cache_key], None


def _build_analyzed_record(
    profile: dict[str, Any],
    candidate_summary: dict[str, str],
    data_label: str,
    jd_payload: dict[str, Any],
    required_skills: list[str],
    preferred_skills: list[str],
    validation_message: str | None = None,
) -> dict[str, Any]:
    """Run matching + explainability for one candidate profile."""
    analysis = analyze_candidate(
        profile,
        jd_payload,
        required_skills,
        preferred_skills,
    )
    return {
        "profile": profile,
        "candidate_summary": candidate_summary,
        "data_label": data_label,
        "source_file": profile.get("source_file") or "N/A",
        "validation_message": validation_message,
        "matching_result": analysis["matching"],
        "explainability_report": analysis["explainability"],
    }


def _render_candidate_dashboard(
    record: dict[str, Any],
    mode: str,
    is_dark: bool,
    key_prefix: str = "single",
) -> None:
    """Render detailed summary, chart, skill pills, evidence, and downloads for one CV."""
    profile = record["profile"]
    candidate_summary = record["candidate_summary"]
    data_label = record["data_label"]
    matching_result = record["matching_result"]
    explainability_report = record["explainability_report"]
    coverage = matching_result["coverage"]

    if mode != "Sample preview":
        st.caption(
            f"Source file: {profile.get('source_file') or 'N/A'} · Processed locally"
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

    if mode == "Sample preview":
        candidate_items = [
            ("Candidate", candidate_summary.get("Candidate", "N/A")),
            (
                "Role",
                candidate_summary.get(
                    "Role", candidate_summary.get("Current role", "N/A")
                ),
            ),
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
                  <div class="kpi-value">{html.escape(format_coverage_percent(value))}</div>
                  <div>{evidenced_count} evidenced · {missing_count} not evidenced · {total} confirmed</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    figure = build_single_skill_chart(
        required_evidenced,
        required_gaps,
        preferred_evidenced,
        preferred_gaps,
        is_dark=is_dark,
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
    cid_slug = (
        ""
        if key_prefix == "single"
        else f"_{(matching_result.get('candidate_id') or 'candidate').lower()}"
    )
    json_col, csv_col = st.columns(2)
    with json_col:
        st.download_button(
            f"Download {sample_prefix} JSON",
            data=json_content,
            file_name=f"{sample_prefix}{cid_slug}_evidence_report.json",
            mime="application/json",
            key=f"{key_prefix}_download_json",
            use_container_width=True,
        )
    with csv_col:
        st.download_button(
            f"Download {sample_prefix} CSV",
            data=csv_content,
            file_name=f"{sample_prefix}{cid_slug}_evidence_report.csv",
            mime="text/csv",
            key=f"{key_prefix}_download_csv",
            use_container_width=True,
        )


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
uploaded_files: list[Any] = []
validation_message = None

if mode == "Upload a CV":
    uploaded_selection = st.sidebar.file_uploader(
        "Upload CV(s) (.pdf or .docx)",
        type=None,
        accept_multiple_files=True,
        key=f"uploaded_cv_{upload_key_counter}",
        on_change=clear_analysis_state,
        help="Upload one or more PDF or DOCX CVs. Files are processed locally; unsupported or unreadable files are flagged individually.",
    )
    uploaded_files = list(uploaded_selection or [])
    if not uploaded_files:
        st.sidebar.caption("Select a PDF or DOCX before analyzing.")

    sample_jds = load_sample_jds()
    if sample_jds:
        presets_by_label = {
            f"{jd.get('job_id', 'JD')} · {jd.get('job_title', 'Untitled')}": jd
            for jd in sample_jds
        }
        st.sidebar.selectbox(
            "Load sample JD preset (optional)",
            ["Custom (manual entry)", *presets_by_label.keys()],
            key=f"jd_preset_{input_key_counter}",
            on_change=apply_jd_preset,
            args=(presets_by_label, input_key_counter),
            help="Optionally prefill the JD fields below from the repository sample JDs, then edit or confirm them.",
        )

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
        disabled=mode == "Upload a CV" and not uploaded_files,
    )

if analyze_clicked and mode == "Upload a CV" and not uploaded_files:
    st.sidebar.warning("Upload a PDF or DOCX before analyzing.")
elif analyze_clicked:
    entries: list[dict[str, Any]] = []
    upload_filename: str | None = None

    if mode == "Sample preview":
        profile = MOCK_ANALYSIS["profile"]
        candidate_summary = MOCK_ANALYSIS["candidate_summary"]
        data_label = "Mock/sample evidence (illustrative)"
        entries.append(
            {
                "profile": profile,
                "candidate_summary": candidate_summary,
                "data_label": data_label,
                "validation_message": None,
            }
        )
    else:
        data_label = "Extracted CV evidence"
        cache = st.session_state.setdefault("uploaded_profiles_cache", {})
        assigned_ids = assign_candidate_ids([file.name for file in uploaded_files])
        batch_key_hash = hashlib.sha256(
            b"\0".join(
                f"{cid}:{file.name}".encode("utf-8") + b":" + file.getvalue()
                for cid, file in zip(assigned_ids, uploaded_files)
            )
        ).hexdigest()

        for cid, uploaded_file in zip(assigned_ids, uploaded_files):
            profile, file_validation_msg = _process_uploaded_file(
                uploaded_file, cid, cache
            )
            entries.append(
                {
                    "profile": profile,
                    "candidate_summary": build_candidate_summary(profile),
                    "data_label": data_label,
                    "validation_message": file_validation_msg,
                }
            )

        if len(entries) == 1:
            validation_message = entries[0]["validation_message"]
            upload_filename = uploaded_files[0].name
        else:
            upload_filename = ", ".join(file.name for file in uploaded_files)

        st.session_state["uploaded_profile"] = entries[0]["profile"]
        st.session_state["uploaded_profile_key"] = batch_key_hash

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
        "entries": entries,
        "data_label": data_label,
        "validation_message": validation_message,
        "inputs": analyzed_inputs,
    }

analysis_state = st.session_state.get("analysis_state")
if analysis_state and analysis_state["mode"] != mode:
    analysis_state = None

entries = analysis_state.get("entries", []) if analysis_state else []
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
elif analysis_state and len(entries) > 1:
    ok_count = sum(1 for item in entries if item["profile"].get("status") == "success")
    status_label = f"{ok_count}/{len(entries)} CVs Parsed · Local"
elif analysis_state and len(entries) == 1 and not validation_message:
    status_label = "Uploaded CV · Local Parse"
elif validation_message:
    status_label = "Upload needs attention"
else:
    status_label = "Awaiting CV"

st.markdown(
    f"""
    <header class="dashboard-header">
      <div>
        <div class="eyebrow">GAMAGE RECRUITERS · INTERNSHIP DEMO</div>
        <h1>CV Analysis System</h1>
        <p>Evidence-based matching · No suitability score or ranking.</p>
      </div>
      <span class="status-pill">{html.escape(status_label)}</span>
    </header>
    """,
    unsafe_allow_html=True,
)

if analysis_state is None:
    st.info(
        "Complete the CV and role inputs in the sidebar, then click Analyze CV. "
        "Sample data will only appear after you analyze the sample preview."
    )
elif len(entries) == 1 and validation_message:
    st.warning(validation_message)
    st.info("Correct the CV upload issue in the sidebar, then click Analyze CV again.")
else:
    if mode == "Sample preview":
        st.info(
            "Sample data only — candidate details, evidence, and coverage below are illustrative."
        )

    required_skills = parse_required_skills(required_text)
    preferred_skills = parse_required_skills(preferred_text)
    jd_payload = {
        "job_id": job_id.strip(),
        "job_title": job_title.strip(),
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "minimum_experience_years": (
            minimum_experience if minimum_experience > 0 else None
        ),
        "education_requirements": parse_required_skills(education_text),
        "preferred_certifications": parse_required_skills(certification_text),
    }

    analyzed_records = [
        _build_analyzed_record(
            entry["profile"],
            entry["candidate_summary"],
            entry["data_label"],
            jd_payload,
            required_skills,
            preferred_skills,
            validation_message=entry.get("validation_message"),
        )
        for entry in entries
    ]
    is_dark = st.get_option("theme.base") == "dark"

    if len(analyzed_records) == 1:
        _render_candidate_dashboard(
            analyzed_records[0],
            mode=mode,
            is_dark=is_dark,
            key_prefix="single",
        )
    else:
        success_count = sum(
            1 for rec in analyzed_records if rec["profile"].get("status") == "success"
        )
        issue_count = len(analyzed_records) - success_count
        if issue_count:
            st.warning(
                f"{success_count} of {len(analyzed_records)} uploaded files parsed successfully; "
                f"{issue_count} file(s) could not be fully parsed and require manual review."
            )
        else:
            st.success(
                f"All {len(analyzed_records)} uploaded CVs parsed and analyzed locally."
            )

        comparison_tab, detail_tab = st.tabs(
            ["Candidate Comparison", "Candidate Details"]
        )

        with comparison_tab:
            st.markdown("### Batch summary & comparison")
            st.caption(
                "Side-by-side skill coverage across uploaded CVs. "
                "Decision support only — candidates are not ranked or scored."
            )
            batch_cols = st.columns(4)
            batch_metrics = (
                ("Uploaded files", len(analyzed_records)),
                ("Parsed successfully", success_count),
                ("Needs attention", issue_count),
                (
                    "Confirmed required skills",
                    analyzed_records[0]["matching_result"]["coverage"][
                        "confirmed_required_count"
                    ],
                ),
            )
            for column, (label, value) in zip(batch_cols, batch_metrics):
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

            comparison_rows = build_comparison_rows(analyzed_records)
            st.dataframe(comparison_rows, use_container_width=True, hide_index=True)

            st.markdown("### Coverage comparison chart")
            comparison_fig = build_comparison_coverage_chart(
                analyzed_records, is_dark=is_dark
            )
            st.plotly_chart(
                comparison_fig, width="stretch", config={"displayModeBar": False}
            )

            matrix_fig = build_skill_matrix_chart(analyzed_records, is_dark=is_dark)
            if matrix_fig is not None:
                st.markdown("### Skill evidence matrix")
                st.caption(
                    "Shows which confirmed required ([Req]) and preferred ([Pref]) skills "
                    "were evidenced per candidate."
                )
                st.plotly_chart(
                    matrix_fig, width="stretch", config={"displayModeBar": False}
                )

            st.markdown("### Batch export")
            batch_json = json.dumps(
                {
                    "data_label": "Extracted CV evidence (batch)",
                    "decision_mode": "decision_support_only",
                    "job": jd_payload,
                    "candidates": [
                        {
                            "candidate_summary": rec["candidate_summary"],
                            "source_file": rec["source_file"],
                            "matching_result": rec["matching_result"],
                            "explainability_report": rec["explainability_report"],
                        }
                        for rec in analyzed_records
                    ],
                },
                indent=2,
                ensure_ascii=False,
            )
            batch_csv = build_batch_evidence_csv(analyzed_records)
            b_json_col, b_csv_col = st.columns(2)
            with b_json_col:
                st.download_button(
                    "Download all candidates JSON",
                    data=batch_json,
                    file_name="batch_evidence_report.json",
                    mime="application/json",
                    key="batch_download_json",
                    use_container_width=True,
                )
            with b_csv_col:
                st.download_button(
                    "Download all candidates CSV",
                    data=batch_csv,
                    file_name="batch_evidence_report.csv",
                    mime="text/csv",
                    key="batch_download_csv",
                    use_container_width=True,
                )

        with detail_tab:
            option_labels = [
                f"{rec['matching_result'].get('candidate_id') or 'N/A'} · "
                f"{rec['source_file']} ({rec['profile'].get('status', 'unknown')})"
                for rec in analyzed_records
            ]
            selected_index = st.selectbox(
                "Select candidate to inspect",
                range(len(analyzed_records)),
                format_func=lambda idx: option_labels[idx],
                key="selected_candidate_index",
            )
            _render_candidate_dashboard(
                analyzed_records[selected_index],
                mode=mode,
                is_dark=is_dark,
                key_prefix=f"detail_{selected_index}",
            )
