"""Part 2 unit, contract and parser-handoff checks using synthetic data only."""
import json
from pathlib import Path

import pytest
from jsonschema import validate

from src.cv_parser import parse_cv
from src.cv_parser.text_preprocessing import split_sections
from src.information_extraction import extract_information
from src.information_extraction.skill_extractor import extract_skills
from src.information_extraction.education_extractor import extract_education
from src.information_extraction.experience_extractor import extract_experience
from src.information_extraction.certification_extractor import extract_certifications

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "docs/schemas/extracted_cv.schema.json").read_text(encoding="utf-8"))


def make_parsed(text, status="success"):
    return {"candidate_id": "TEST001", "source_file": "synthetic.docx", "status": status,
            "error": None if status == "success" else "Parser could not read CV", "clean_text": text,
            "sections": split_sections(text), "warnings": []}


@pytest.mark.parametrize("phrase,expected", [
    ("MS Excel, Excel, Microsoft Excel", {"Microsoft Excel"}),
    ("OOP, RESTful APIs, GitHub", {"Object-Oriented Programming", "REST APIs", "Git"}),
    ("Requirements Elicitation; Business Process Modeling; Stakeholder Engagement", {"Requirements Gathering", "Business Process Modelling", "Stakeholder Management"}),
    ("ML, Statistical Modelling, Data Pre-processing", {"Machine Learning", "Statistical Analysis", "Data Preprocessing"}),
    ("Recruitment Support | Communication Skills | Employee Records Maintenance | MS Word", {"Recruitment Coordination", "Communication", "Employee Records Management", "Microsoft Word"}),
    ("mysql, JavaScript, SQLAlchemy, Pythonista", {"MySQL"}),
    ("Power\nBI and Stakeholder\nManagement", {"Power BI", "Stakeholder Management"}),
    ("PYTHON, python, Python", {"Python"}),
    ("", set()),
])
def test_skills_dictionary(phrase, expected):
    actual, source = extract_skills({"skills": phrase})
    assert set(actual) == expected
    assert set(source) == expected
    assert all(ev['text'] in phrase for values in source.values() for ev in values)


@pytest.mark.parametrize("phrase,expected", [
    ("Currently learning Git.", set()),
    ("Currently learning\nSQL", set()),
    ("No experience with Python or SQL; skilled in Java.", {"Java"}),
    ("Python (learning), Java", {"Java"}),
    ("Interested in Machine Learning. Skilled in SQL.", {"SQL"}),
    ("Not familiar with AWS, but experienced in Docker.", {"Docker"}),
])
def test_non_evidenced_skills(phrase, expected):
    actual, _ = extract_skills({"summary": phrase})
    assert set(actual) == expected


@pytest.mark.parametrize("phrase,expected", [
    ("Skilled in Machine Learning and Python.", {"Machine Learning", "Python"}),
    ("Skilled in Deep Learning and Python.", {"Deep Learning", "Python"}),
    ("MACHINE   LEARNING, SQL", {"Machine Learning", "SQL"}),
    ("Machine Learning and Deep Learning and Python", {"Machine Learning", "Deep Learning", "Python"}),
    ("Machine Learning\nPython and SQL", {"Machine Learning", "Python", "SQL"}),
    ("Machine\nLearning and Python", {"Machine Learning", "Python"}),
    ("Currently learning Machine\nLearning and Python", set()),
    ("Learning\nPython and SQL", set()),
    ("Built dashboards without supervision using Power BI.", {"Power BI"}),
    ("Worked without assistance using Python and SQL.", {"Python", "SQL"}),
    ("Currently learning Machine Learning and Python.", set()),
    ("Learning Python and SQL.", set()),
    ("Studying Python.", set()),
    ("Without experience in Python or SQL.", set()),
    ("Without any prior knowledge of Python, but skilled in Java.", {"Java"}),
    ("Without exposure to Python; experienced in SQL.", {"SQL"}),
    ("Without proficiency with Python.", set()),
    ("Without skills in Python.", set()),
    ("Currently learning\nMachine Learning and Python", set()),
    ("Interested in Deep Learning, but experienced in Python.", {"Python"}),
])
def test_context_filter_regressions(phrase, expected):
    actual, source = extract_skills({"summary": phrase})
    assert set(actual) == expected
    assert set(source) == expected
    assert all(ev["text"] in phrase for values in source.values() for ev in values)


@pytest.mark.parametrize("modifier", ["reinforcement", "transfer", "supervised", "unsupervised", "statistical", "e-"])
def test_other_learning_compounds_do_not_suppress_known_skills(modifier):
    phrase = f"Worked on {modifier}{'' if modifier.endswith('-') else ' '}learning using Python."
    actual, _ = extract_skills({"projects": phrase})
    assert actual == ["Python"]


def test_machine_learning_certification_not_filtered():
    names, source = extract_certifications("Machine Learning Certificate\nCurrently pursuing AWS certification")
    assert names == ["Machine Learning Certificate"]
    assert source["Machine Learning Certificate"][0]["text"] == "Machine Learning Certificate"


def test_positive_evidence_elsewhere_not_erased():
    skills, sources = extract_skills({"summary": "Currently learning Git.", "experience": "Used Git for version control."})
    assert skills == ["Git"]
    assert sources['Git'] == [{"section": "experience", "text": "Used Git for version control."}]


def test_no_skills_in_certifications_header_or_education():
    skills, _ = extract_skills({"header": "Python Tester", "education": "Bachelor in Data Analysis", "certifications": "AWS Certified Cloud Practitioner"})
    assert skills == []


def test_extract_skills_from_experience_and_projects():
    skills, sources = extract_skills({"experience": "Used SQL.", "projects": "Built a prototype using Power BI."})
    assert set(skills) == {"SQL", "Power BI"}
    assert sources['Power BI'][0]['section'] == 'projects'


def test_education_multiple_and_missing_institution():
    rows = extract_education("BSc in Computing\nExample University\n2020 - 2023\nDiploma in Business\n2024")
    assert len(rows) == 2
    assert rows[0]['institution'] == 'Example University'
    assert rows[0]['dates'] == '2020 - 2023'
    assert rows[1]['institution'] is None
    assert rows[1]['dates'] == '2024'


def test_education_table():
    row, = extract_education("MBA | Sample College | 2022 - 2024")
    assert (row['degree'], row['institution'], row['dates']) == ('MBA', 'Sample College', '2022 - 2024')


def test_certifications_preserve_evidence_and_deduplicate():
    text = "ECBA (Synthetic Sample Credential)\nECBA\nCurrently pursuing PMP\nNone"
    names, source = extract_certifications(text)
    assert names == ['ECBA']
    assert source['ECBA'][0]['text'] == 'ECBA (Synthetic Sample Credential)'
    assert len(source['ECBA']) == 2


@pytest.mark.parametrize("text", ["", "None", "No certifications yet", "PMP (in progress)"])
def test_missing_certifications(text):
    assert extract_certifications(text) == ([], {})


def test_experience_dates_and_overlap():
    text = "Data Analyst\nExample Company\nJanuary 2023 - December 2024\nJunior Analyst\nOther Company\nJanuary 2024 - December 2025"
    jobs, total, source = extract_experience(text)
    assert [j['years'] for j in jobs] == [2, 2]
    assert total == 3
    assert len(source) == 2


def test_experience_inline_dates():
    jobs, total, _ = extract_experience("Systems Engineer at Example Ltd | Jan 2024 - Dec 2024")
    assert len(jobs) == 1
    assert jobs[0]['job_title'] == 'Systems Engineer'
    assert jobs[0]['company'] == 'Example Ltd'
    assert total == 1


@pytest.mark.parametrize("dates", ["2020 - 2022", "January 2024 - Present", "December 2024 - January 2024"])
def test_unknown_experience_duration(dates):
    jobs, total, _ = extract_experience(f"Software Engineer\nExample Ltd\n{dates}")
    assert jobs[0]['years'] is None
    assert total is None


def test_experience_explicit_summary_and_absence():
    assert extract_experience("", "Analyst with 2.5 years of experience.")[1] == 2.5
    assert extract_experience("", "Recent graduate seeking a role.")[1] == 0
    assert extract_experience("No work experience")[1] == 0


@pytest.mark.parametrize("status", ["empty", "failed"])
def test_failed_parser_skips_extraction(status):
    profile = extract_information(make_parsed("Skills: Python", status))
    assert profile['status'] == status
    assert profile['skills'] == []
    assert profile['error'] == 'Parser could not read CV'
    assert profile['total_experience_years'] is None
    validate(profile, SCHEMA)


def test_empty_successful_parser_text():
    result = extract_information(make_parsed(""))
    assert result['status'] == 'empty'
    validate(result, SCHEMA)


def test_full_profile_and_schema():
    parsed = make_parsed("Synthetic Candidate\nEmail: test@example.com\nSkills: SQL, MS Excel\nEducation\nDiploma in Computing\nExample College\nExperience\nData Analyst\nExample Ltd\nJanuary 2024 - December 2024\nCertifications: ECBA")
    profile = extract_information(parsed)
    assert profile['candidate_id'] == parsed['candidate_id']
    assert set(profile['skills']) == {'SQL', 'Microsoft Excel'}
    assert profile['education'][0]['degree'] == 'Diploma in Computing'
    assert profile['total_experience_years'] == 1
    assert profile['certifications'] == ['ECBA']
    assert 'test@example.com' not in json.dumps(profile)
    validate(profile, SCHEMA)


SAMPLES = sorted(p for p in (ROOT / 'data/sample_cvs').rglob('*') if p.is_file() and p.name != '.gitkeep')


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: p.stem)
def test_parser_handoff(path):
    parsed = parse_cv(path)
    result = extract_information(parsed)
    validate(result, SCHEMA)
    assert result['candidate_id'] == parsed['candidate_id']
    assert result['status'] == parsed['status']
    assert set(result['skills']) == set(result['skill_evidence'])
    assert set(result['certifications']) == set(result['certification_evidence'])
    if parsed['status'] != 'success':
        assert not result['skills'] and not result['experience'] and not result['education'] and not result['certifications']
        assert result['total_experience_years'] is None
    evs = [ev for group in (result['skill_evidence'], result['certification_evidence']) for vals in group.values() for ev in vals]
    evs += [ev for field in ('education', 'experience') for item in result[field] for ev in item['evidence']]
    evs += result['total_experience_evidence']
    for ev in evs:
        assert ev['text'] in parsed['sections'][ev['section']]
    if result['candidate_id'] in ('C004', 'C008', 'C012', 'C016', 'C020'):
        learning = {'C004': 'Git', 'C008': 'Data Cleaning', 'C012': 'Microsoft Excel', 'C016': 'SQL', 'C020': 'HR Administration'}
        assert learning[result['candidate_id']] not in result['skills']
