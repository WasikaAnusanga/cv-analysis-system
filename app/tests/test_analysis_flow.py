import json
from pathlib import Path

from streamlit.testing.v1 import AppTest


def _app():
    app_path = Path(__file__).resolve().parents[1] / "main.py"
    return AppTest.from_file(app_path, default_timeout=15).run()


def _analyze_button(app):
    submit_buttons = app.get("form_submit_button")
    if submit_buttons:
        return submit_buttons[0]
    return next(b for b in app.button if b.label == "Analyze CV")


def test_dashboard_waits_for_analyze_cv():
    app = _app()

    assert not app.exception
    assert any("click Analyze CV" in item.value for item in app.info)
    assert len(app.get("plotly_chart")) == 0
    assert len(app.get("download_button")) == 0
    assert _analyze_button(app).label == "Analyze CV"
    assert app.text_area[0].label == (
        "Job description (reference only; not passed to matchers)"
    )
    assert "reference only" in app.text_area[0].help.lower()
    assert "not parsed or passed to the matching or explainability backends" in (
        app.text_area[0].help.lower()
    )
    styles = next(item.value for item in app.markdown if "stTextInput" in item.value)
    assert (
        '[data-testid="stSidebar"] [data-testid="stTextInput"] '
        '[data-testid="InputInstructions"]'
    ) in styles
    assert "display: none !important;" in styles
    theme_styles = next(
        item.value for item in app.markdown if ".dashboard-header" in item.value
    )
    assert 'main[data-testid="stMain"] .block-container' in theme_styles
    assert "padding-top: 2.75rem;" in theme_styles
    assert (
        'section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]'
        in theme_styles
    )
    assert (
        'section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] h2'
        in theme_styles
    )
    assert "padding-top: 0;" in theme_styles
    assert "margin-top: 0;" in theme_styles
    assert "margin: 0 0 1.4rem;" in theme_styles


def test_analyze_cv_stores_inputs_and_renders_sample_dashboard():
    app = _app()
    app.text_area[0].set_value("Sample role details")
    app.text_area[1].set_value("Python, SQL")
    app.text_area[2].set_value("Tableau")
    app.number_input[0].set_value(2.5)
    app.text_area[3].set_value("BSc")
    app.text_area[4].set_value("PMP")
    _analyze_button(app).click().run()

    assert not app.exception
    assert app.session_state["analysis_triggered"] is True
    assert app.session_state["last_analyzed_inputs"] == {
        "mode": "Sample preview",
        "job_title": "Data Analyst",
        "job_id": "SAMPLE-JD-001",
        "job_description": "Sample role details",
        "required_skills": "Python, SQL",
        "preferred_skills": "Tableau",
        "minimum_experience_years": 2.5,
        "education_requirements": "BSc",
        "preferred_certifications": "PMP",
        "cv_filename": None,
    }
    assert len(app.get("plotly_chart")) == 1
    assert [button.label for button in app.get("download_button")] == [
        "Download sample JSON",
        "Download sample CSV",
    ]
    assert any("JD Matching coverage" in item.value for item in app.markdown)
    assert any("Explainability report" in item.value for item in app.markdown)
    assert any("decision_support_only" in str(item.value) for item in app.json)
    assert any("Preferred skill coverage" in item.value for item in app.markdown)
    assert any(
        "Decision mode: decision_support_only" in item.value for item in app.caption
    )
    assert "minimum_experience_years" in str(app.json[0].value)
    assert "BSc" in str(app.json[0].value)
    assert "PMP" in str(app.json[0].value)
    assert [item.label for item in app.text_input] == [
        "Job title",
        "Job ID (optional)",
    ]
    chart_spec = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert chart_spec["layout"]["height"] == 190
    assert chart_spec["data"][0]["y"] == [
        "Required · evidenced",
        "Required · not evidenced",
        "Preferred · evidenced",
        "Preferred · not evidenced",
    ]
    expander_labels = [item.label for item in app.get("expander")]
    assert "Warnings (0)" in expander_labels
    assert "Required evidence (2)" in expander_labels
    assert "Required not evidenced (0)" in expander_labels
    assert "Preferred evidence (1)" in expander_labels
    assert "Preferred not evidenced (0)" in expander_labels


def test_source_radio_switch_clears_dashboard_without_submit():
    app = _app()
    _analyze_button(app).click().run()
    assert len(app.get("plotly_chart")) == 1

    app.radio[0].set_value("Upload a CV").run()

    assert not app.exception
    assert "analysis_state" not in app.session_state
    assert len(app.get("plotly_chart")) == 0
    assert len(app.get("download_button")) == 0
    assert len(app.file_uploader) == 1
    assert any("Select a PDF or DOCX before analyzing." in item.value for item in app.caption)
    assert app.text_area[0].value == ""
    assert app.text_area[1].value == ""
    assert _analyze_button(app).disabled


def test_reset_clears_analysis_inputs_and_rotates_upload_key():
    app = _app()
    app.radio[0].set_value("Upload a CV").run()
    app.file_uploader[0].upload("resume.pdf", b"not parsed before submit", "application/pdf").run()
    previous_upload_key = app.file_uploader[0].key
    previous_input_key_counter = app.session_state["input_key_counter"]
    assert app.file_uploader[0].value is not None
    assert len(app.get("plotly_chart")) == 0
    assert len(app.get("download_button")) == 0
    assert not _analyze_button(app).disabled
    app.text_area[0].set_value("Previous upload JD")
    app.text_area[1].set_value("Previous upload skill")
    app.text_area[2].set_value("Preferred skill")
    app.text_area[3].set_value("BSc")
    app.text_area[4].set_value("PMP")
    app.number_input[0].set_value(3.0)
    _analyze_button(app).click().run()
    assert app.session_state["analysis_triggered"] is True
    assert app.session_state["last_analyzed_inputs"]["job_description"] == "Previous upload JD"
    assert app.session_state["last_analyzed_inputs"]["required_skills"] == "Previous upload skill"
    assert app.session_state["last_analyzed_inputs"]["preferred_skills"] == "Preferred skill"
    assert app.session_state["last_analyzed_inputs"]["minimum_experience_years"] == 3.0
    assert app.session_state["last_analyzed_inputs"]["education_requirements"] == "BSc"
    assert app.session_state["last_analyzed_inputs"]["preferred_certifications"] == "PMP"
    assert "uploaded_profile" in app.session_state
    assert "uploaded_profile_key" in app.session_state
    assert len(app.get("download_button")) == 2

    next(button for button in app.button if button.label == "Reset / clear inputs").click().run()

    assert not app.exception
    assert "analysis_state" not in app.session_state
    assert "analysis_triggered" not in app.session_state
    assert "last_analyzed_inputs" not in app.session_state
    assert "uploaded_profile" not in app.session_state
    assert "uploaded_profile_key" not in app.session_state
    assert app.session_state["upload_key_counter"] == 1
    assert app.session_state["input_key_counter"] == previous_input_key_counter + 1
    assert app.session_state["analysis_source"] == "Upload a CV"
    assert app.radio[0].value == "Upload a CV"
    assert app.file_uploader[0].key != previous_upload_key
    assert not app.file_uploader[0].value
    assert app.text_area[0].value == ""
    assert app.text_area[1].value == ""
    assert app.text_area[0].label == (
        "Job description (reference only; not passed to matchers)"
    )
    assert "not parsed or passed to the matching or explainability backends" in (
        app.text_area[0].help.lower()
    )
    assert app.text_area[2].value == ""
    assert app.text_area[3].value == ""
    assert app.text_area[4].value == ""
    assert app.text_input[0].value == ""
    assert app.text_input[1].value == ""
    assert app.number_input[0].value == 0.0
    assert _analyze_button(app).disabled
    next_input_key_counter = app.session_state["input_key_counter"]
    assert app.session_state[f"jd_text_{next_input_key_counter}"] == ""
    assert app.session_state[f"skills_text_{next_input_key_counter}"] == ""
    assert app.session_state[f"preferred_skills_text_{next_input_key_counter}"] == ""
    assert app.session_state[f"education_requirements_{next_input_key_counter}"] == ""
    assert app.session_state[f"preferred_certifications_{next_input_key_counter}"] == ""
    assert app.session_state[f"minimum_experience_{next_input_key_counter}"] == 0.0
    assert app.session_state[f"job_title_{next_input_key_counter}"] == ""
    assert app.session_state[f"job_id_{next_input_key_counter}"] == ""
    assert f"jd_text_{previous_input_key_counter}" not in app.session_state
    assert f"skills_text_{previous_input_key_counter}" not in app.session_state
    assert f"preferred_skills_text_{previous_input_key_counter}" not in app.session_state
    assert f"sample_job_description_{previous_input_key_counter}" not in app.session_state
    assert f"sample_required_skills_{previous_input_key_counter}" not in app.session_state
    assert len(app.get("plotly_chart")) == 0
    assert len(app.get("download_button")) == 0
    assert not any("Sample data only" in item.value for item in app.info)
    assert any(
        "Select a PDF or DOCX before analyzing." in item.value for item in app.caption
    )
    header = next(item.value for item in app.markdown if "<header" in item.value)
    assert "Awaiting CV" in header
    assert "Mock Sample Data" not in header


def test_sample_jd_preset_prefills_sidebar_fields():
    app = _app()
    app.radio[0].set_value("Upload a CV").run()
    assert len(app.selectbox) == 1

    app.selectbox[0].set_value("JD001 · Software Engineer").run()

    assert not app.exception
    assert app.text_input[0].value == "Software Engineer"
    assert app.text_input[1].value == "JD001"
    assert "Python" in app.text_area[1].value
    assert app.number_input[0].value == 2.0


def test_multi_cv_upload_renders_comparison_charts_and_batch_exports():
    repo_root = Path(__file__).resolve().parents[2]
    cv1 = repo_root / "data" / "sample_cvs" / "docx" / "C001_Software_Engineer.docx"
    cv2 = repo_root / "data" / "sample_cvs" / "pdf" / "C002_Software_Engineer.pdf"
    cv_bad = repo_root / "data" / "sample_cvs" / "edge_cases" / "C024_Unsupported_CV.txt"

    app = _app()
    app.radio[0].set_value("Upload a CV").run()
    app.selectbox[0].set_value("JD001 · Software Engineer").run()
    app.file_uploader[0].upload(
        cv1.name,
        cv1.read_bytes(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    app.file_uploader[0].upload(cv2.name, cv2.read_bytes(), "application/pdf")
    app.file_uploader[0].upload(cv_bad.name, cv_bad.read_bytes(), "text/plain").run()
    _analyze_button(app).click().run()

    assert not app.exception
    assert any("2 of 3 uploaded files parsed successfully" in w.value for w in app.warning)
    assert len(app.get("dataframe")) == 1
    assert len(app.get("plotly_chart")) == 3
    download_labels = [button.label for button in app.get("download_button")]
    assert "Download all candidates JSON" in download_labels
    assert "Download all candidates CSV" in download_labels


def test_empty_required_skills_displays_na_coverage():
    app = _app()
    app.text_area[1].set_value("")
    _analyze_button(app).click().run()

    assert not app.exception
    assert any("N/A" in item.value for item in app.markdown)
