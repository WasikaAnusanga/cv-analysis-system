import csv
from io import StringIO
from unittest.mock import patch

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
    build_skill_matrix_chart,
    render_analysis_warnings,
    render_explainability_report,
    render_reference_context,
    render_skill_pills,
)


def _analysis():
    profile = {
        "candidate_id": "C001",
        "status": "success",
        "warnings": [],
        "skills": ["Python", "SQL", "Excel"],
        "skill_evidence": {
            "Python": [{"section": "experience", "text": "Used Python for analysis."}],
            "SQL": [{"section": "projects", "text": "Queried data with SQL."}],
            "Excel": [{"section": "skills", "text": "Advanced Excel."}],
        },
        "total_experience_years": 3,
    }
    jd = {
        "job_id": "JD-01",
        "job_title": "Analyst",
        "required_skills": ["Python", "Tableau"],
        "preferred_skills": ["SQL", "Excel"],
    }
    return analyze_candidate(profile, jd, jd["required_skills"], jd["preferred_skills"])


def test_required_and_preferred_matching_and_explainability_are_mapped():
    result = _analysis()
    matching = result["matching"]
    report = result["explainability"]

    assert matching["candidate_id"] == "C001"
    assert matching["job_id"] == "JD-01"
    assert matching["job_title"] == "Analyst"
    assert matching["cv_status"] == "success"
    assert matching["evidenced_required_skills"] == ["Python"]
    assert matching["not_evidenced_required_skills"] == ["Tableau"]
    assert matching["evidenced_preferred_skills"] == ["SQL", "Microsoft Excel"]
    assert matching["not_evidenced_preferred_skills"] == []
    assert matching["coverage"] == {
        "confirmed_required_count": 2,
        "evidenced_required_count": 1,
        "missing_required_count": 1,
        "required_skill_coverage": 0.5,
        "confirmed_preferred_count": 2,
        "evidenced_preferred_count": 2,
        "preferred_skill_coverage": 1.0,
        "decision_mode": "decision_support_only",
    }
    assert "score" not in matching
    assert report["required_skills"]["evidenced"][0]["evidence"][0] == {
        "section": "experience",
        "text": "Used Python for analysis.",
    }
    assert report["required_skills"]["not_evidenced"][0] == {
        "skill": "Tableau",
        "status": "not_evidenced",
        "explanation": "This skill was not evidenced in the candidate's CV.",
    }
    assert report["preferred_skills"]["evidenced"][1]["evidence_status"] == "evidenced"
    assert report["reference_context"]["cv_total_experience_years"] == 3
    assert report["decision_mode"] == "decision_support_only"


def test_skill_parser_splits_lines_and_deduplicates_case_insensitively():
    assert parse_required_skills("Python, SQL\npython, Tableau") == [
        "Python",
        "SQL",
        "Tableau",
    ]


def test_csv_exports_both_skill_types_and_missing_skill_explanations():
    result = _analysis()
    content = build_evidence_csv(
        {
            "data_label": "Test",
            "matching_result": result["matching"],
            "explainability_report": result["explainability"],
        }
    )
    rows = list(csv.DictReader(StringIO(content)))

    assert {row["skill_type"] for row in rows} == {"required", "preferred"}
    gap = next(row for row in rows if row["skill"] == "Tableau")
    assert gap["evidence_status"] == "not_evidenced"
    assert gap["explanation"] == "This skill was not evidenced in the candidate's CV."
    assert gap["coverage"] == "0.5"
    assert gap["decision_mode"] == "decision_support_only"


def test_presentation_renders_evidence_status_and_gap_explanation():
    result = _analysis()["explainability"]
    with patch("app.components.presentation.st.markdown") as markdown, patch(
        "app.components.presentation.st.write"
    ) as write, patch("app.components.presentation.st.caption"):
        with patch("app.components.presentation.st.text_input") as filter_control, patch(
            "app.components.presentation.st.expander"
        ) as expander:
            render_explainability_report(result)

    rendered = " ".join(str(call.args[0]) for call in write.call_args_list)
    assert "evidenced" in rendered
    assert "This skill was not evidenced in the candidate's CV." in rendered
    assert "Python · evidenced" in rendered
    assert "Tableau · not_evidenced" in rendered
    assert "SQL · evidenced" in rendered
    assert "Microsoft Excel · evidenced" in rendered
    filter_control.assert_not_called()
    assert any("experience" in str(call.args[0]) for call in markdown.call_args_list)
    assert [call.args[0] for call in expander.call_args_list] == [
        "Required evidence (1)",
        "Required not evidenced (1)",
        "Preferred evidence (2)",
        "Preferred not evidenced (0)",
    ]


def test_reference_context_compares_jd_requirements_to_extracted_values():
    context = {
        "minimum_experience_years": 2,
        "cv_total_experience_years": 3,
        "education_requirements": ["BSc"],
        "preferred_certifications": ["PMP"],
    }
    profile = {
        "education": [{"degree": "BSc Computer Science", "institution": "Example University"}],
        "certifications": ["PMP"],
    }
    with patch("app.components.presentation.st.table") as table, patch(
        "app.components.presentation.st.caption"
    ):
        render_reference_context(context, profile)

    rows = table.call_args.args[0]
    assert rows[0]["JD reference"] == "At least 2 years"
    assert rows[0]["Extracted CV"] == "3 years"
    assert rows[1]["JD reference"] == "BSc"
    assert rows[1]["Extracted CV"] == "BSc Computer Science — Example University"
    assert rows[2]["JD reference"] == "PMP"
    assert rows[2]["Extracted CV"] == "PMP"


def test_matching_and_explainability_warnings_are_visible_without_duplicates():
    matching_warnings = ["Unmapped required JD skill: Custom"]
    explainability_warnings = matching_warnings + [
        "CV evidence was unavailable for matched skills: Custom"
    ]
    with patch("app.components.presentation.st.expander") as expander, patch(
        "app.components.presentation.st.text"
    ) as text:
        render_analysis_warnings(matching_warnings, explainability_warnings)

    assert expander.call_args.args[0] == "Warnings (3)"
    assert [call.args[0] for call in text.call_args_list] == [
        "Matching: Unmapped required JD skill: Custom",
        "Explainability: Unmapped required JD skill: Custom",
        "Explainability: CV evidence was unavailable for matched skills: Custom",
    ]


def test_confirmed_skill_pills_use_confirmed_tone():
    with patch("app.components.presentation.st.markdown") as markdown:
        render_skill_pills(["Python", "SQL"], "confirmed")

    assert "skill-pill confirmed" in markdown.call_args.args[0]


def test_load_sample_jds_loads_repository_presets():
    presets = load_sample_jds()
    assert len(presets) >= 5
    assert presets[0]["job_id"] == "JD001"
    assert "Python" in presets[0]["required_skills"]


def test_build_candidate_summary_uses_evidenced_years_and_na_fallbacks():
    summary = build_candidate_summary(
        {
            "candidate_id": "C010",
            "experience": [{"job_title": "Data Analyst"}],
            "education": [{"degree": "BSc Statistics"}],
            "total_experience_years": 2.5,
            "total_experience_evidence": [{"section": "experience", "text": "2022-2025"}],
            "certifications": ["PL-300"],
        }
    )
    assert summary == {
        "Candidate": "C010",
        "Role": "Data Analyst",
        "Experience": "2.5 years",
        "Education": "BSc Statistics",
        "Location": "N/A",
        "Certifications": "PL-300",
    }

    fallback_summary = build_candidate_summary({"candidate_id": "C011"})
    assert fallback_summary["Experience"] == "N/A"
    assert fallback_summary["Role"] == "N/A"


def test_batch_comparison_and_csv_export_across_multiple_candidates():
    res1 = _analysis()
    profile2 = {
        "candidate_id": "C002",
        "source_file": "C002.pdf",
        "status": "failed",
        "skills": [],
        "skill_evidence": {},
        "warnings": ["Corrupted PDF"],
    }
    jd = {
        "job_id": "JD-01",
        "job_title": "Analyst",
        "required_skills": ["Python", "Tableau"],
        "preferred_skills": ["SQL", "Excel"],
    }
    res2 = analyze_candidate(profile2, jd, jd["required_skills"], jd["preferred_skills"])
    records = [
        {
            "profile": {"candidate_id": "C001", "source_file": "C001.docx", "status": "success"},
            "candidate_summary": build_candidate_summary({"candidate_id": "C001"}),
            "data_label": "Extracted CV evidence",
            "source_file": "C001.docx",
            "matching_result": res1["matching"],
            "explainability_report": res1["explainability"],
        },
        {
            "profile": profile2,
            "candidate_summary": build_candidate_summary(profile2),
            "data_label": "Extracted CV evidence",
            "source_file": "C002.pdf",
            "matching_result": res2["matching"],
            "explainability_report": res2["explainability"],
        },
    ]

    rows = build_comparison_rows(records)
    assert len(rows) == 2
    assert rows[0]["Candidate ID"] == "C001"
    assert rows[0]["Required coverage"] == "50%"
    assert rows[1]["Parse status"] == "failed"
    assert rows[1]["Required coverage"] == "0%"

    bar_fig = build_comparison_coverage_chart(records)
    assert len(bar_fig.data) == 4
    assert list(bar_fig.data[0].x) == ["C001", "C002"]

    matrix_fig = build_skill_matrix_chart(records)
    assert matrix_fig is not None
    assert list(matrix_fig.data[0].x) == ["C001", "C002"]

    csv_text = build_batch_evidence_csv(records)
    csv_rows = list(csv.DictReader(StringIO(csv_text)))
    assert {row["candidate_id"] for row in csv_rows} == {"C001", "C002"}
    assert {row["source_file"] for row in csv_rows} == {"C001.docx", "C002.pdf"}
