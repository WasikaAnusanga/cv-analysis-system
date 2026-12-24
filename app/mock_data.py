"""Clearly labeled sample content for previewing the web app without matching."""

MOCK_REQUIRED_SKILLS = ["Python", "SQL", "Tableau", "Power BI", "Excel"]

MOCK_JOB_DESCRIPTION = (
    "SAMPLE JOB DESCRIPTION — Data Analyst\n"
    "This mock role uses Python and SQL to prepare data, build dashboards in Tableau "
    "or Power BI, and communicate findings. Excel is also listed as a requirement."
)

MOCK_ANALYSIS = {
    "candidate_summary": {
        "Candidate": "SAMPLE CANDIDATE · C-EXAMPLE",
        "Current role": "Data Analyst (mock)",
        "Experience": "3 years (mock)",
        "Education": "BSc in Statistics (mock)",
        "Location": "Sample location",
        "Certifications": "Sample data only",
    },
    "profile": {
        "status": "success",
        "skill_evidence": {
            "Python": [
                {"section": "experience", "text": "Used Python to clean and analyze monthly sales data."}
            ],
            "SQL": [
                {"section": "projects", "text": "Wrote SQL queries to combine customer and order tables."}
            ],
            "Tableau": [
                {"section": "skills", "text": "Tools: Tableau"}
            ],
        },
    },
}
