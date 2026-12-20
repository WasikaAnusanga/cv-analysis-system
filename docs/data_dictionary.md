# Data Dictionary

All data in this repository is **synthetic**. Names, companies, institutions, emails and phone numbers are fictional. No real CVs are stored in the repository.

## 1. Dataset overview

| Item | Count |
|---|---|
| Job descriptions (JD001-JD005) | 5 |
| Sample CVs for matching (C001-C020) | 20 (10 DOCX, 10 PDF) |
| Edge-case files for parser testing (C021-C025) | 5 |
| Labelled CV-JD pairs | 32 (20 own-role, 12 cross-role) |

CV scenarios (5 CVs each): `strong` (all required skills stated), `partial` (about half), `weak` (one skill, fresher), `tricky` (different wording and headings, one skill only "currently learning").

## 2. Folder layout

| Path | Content |
|---|---|
| `data/job_descriptions/` | One JSON file per job description |
| `data/sample_cvs/docx/`, `data/sample_cvs/pdf/` | Synthetic CVs |
| `data/sample_cvs/edge_cases/` | Files used to test parser error handling |
| `data/metadata/` | `jobs.csv`, `candidates.csv`, `cv_jd_labels.csv`, `accepted_skill_forms.json` |
| `data/processed/` | Parser output (one JSON per CV, not committed) |
| `docs/schemas/parsed_cv.schema.json` | JSON schema of the parser output |

## 3. `data/metadata/jobs.csv`

| Column | Type | Description | Example |
|---|---|---|---|
| job_id | string | Unique JD ID | JD001 |
| job_title | string | Job title | Software Engineer |
| jd_file_name | string | JSON file in `data/job_descriptions/` | JD001_Software_Engineer.json |
| dataset_type | string | `synthetic` | synthetic |

## 4. `data/metadata/candidates.csv`

| Column | Type | Description | Allowed values / example |
|---|---|---|---|
| candidate_id | string | Unique CV ID, also the filename prefix | C001 |
| job_role | string | Role the CV was written for | Data Analyst |
| cv_file_name | string | File inside `data/sample_cvs/` | C005_Data_Analyst.docx |
| file_format | string | File extension | docx, pdf, txt |
| dataset_type | string | Origin of the file | synthetic, synthetic_edge_case |
| scenario | string | Type of test CV | strong, partial, weak, tricky, edge_case |
| expected_parse_status | string | Status the parser should return | success, empty, failed |

## 5. `data/metadata/cv_jd_labels.csv`

One row per CV-JD pair (ground truth for matching evaluation).

| Column | Type | Description | Example |
|---|---|---|---|
| candidate_id | string | CV ID | C001 |
| job_id | string | JD ID | JD001 |
| evidenced_required_skills | string, `\|`-separated | JD required skills explicitly stated in the CV | Python\|SQL\|Git |
| not_evidenced_required_skills | string, `\|`-separated | JD required skills not stated in the CV (empty if none) | Java\|REST APIs |
| evidence_notes | string | Short reason for the label | 3 of 6 required skills explicitly stated (partial CV) |

Coverage indicator for a pair = number of evidenced required skills / number of required skills.

## 6. `data/metadata/accepted_skill_forms.json`

Maps each canonical skill name to the wordings accepted as evidence.
Example: `"Microsoft Excel": ["Microsoft Excel", "MS Excel", "Excel"]`.

## 6b. `data/metadata/cv_extraction_labels.json`

Ground truth for **information extraction** (precision / recall / F1). One entry per CV (C001-C020).

| Field | Type | Description |
|---|---|---|
| job_role | string | Role the CV was written for |
| skills | list of strings | All skills explicitly stated in the CV (canonical names; see `accepted_skill_forms.json`) |
| education | list of objects | `degree`, `institution` |
| certifications | list of strings | Certification names |
| experience | list of objects | `job_title`, `company`, `years` |
| total_experience_years | integer | Years of work experience (0 for fresh graduates) |

## 7. Job description JSON (`data/job_descriptions/*.json`)

| Field | Type | Description |
|---|---|---|
| job_id | string | Unique JD ID |
| job_title | string | Job title |
| company_name | string | Fictional company |
| employment_type | string | e.g. Full-time |
| job_description | string | Short role summary |
| required_skills | list of strings | Skills used for matching and coverage |
| preferred_skills | list of strings | Nice-to-have skills (not used in coverage) |
| education_requirements | list of strings | Required qualifications |
| minimum_experience_years | integer | Minimum years of experience |
| preferred_certifications | list of strings | Nice-to-have certifications |
| responsibilities | list of strings | Main duties |
| dataset_type | string | `synthetic` |

## 8. Parser output JSON (`data/processed/*.json`)

Defined formally in `docs/schemas/parsed_cv.schema.json`. This is the handoff format to the NLP & Information Extraction group.

| Field | Type | Description |
|---|---|---|
| candidate_id | string | ID taken from the filename prefix (e.g. C001), otherwise generated |
| source_file | string | Original file name |
| file_format | string | pdf, docx or unsupported |
| status | string | `success`, `empty` (no text, e.g. scanned PDF) or `failed` (unreadable / unsupported) |
| error | string or null | Reason when status is not `success` |
| page_count | integer or null | Pages (PDF only; null for DOCX) |
| raw_text | string | Text exactly as extracted |
| clean_text | string | Text after cleaning (unicode, bullets, whitespace) |
| sections | object | Canonical section name to text: header, summary, skills, experience, education, certifications, projects |
| warnings | list of strings | Non-fatal issues (tables flattened, no skills section, little text) |

## 9. Labelling rules

1. A skill is **evidenced** only if the CV explicitly states it (skills list, summary, experience or project text).
2. Accepted spelling variants count (see `accepted_skill_forms.json`).
3. "Currently learning X" does **not** count as evidence for X.
4. Skills are **not inferred** (e.g. "MySQL" does not count as "SQL").
5. Only required skills are labelled. Preferred skills are ignored.

## 10. Known limitations

- Scanned (image-only) PDFs are reported as `empty`; OCR is not supported.
- Tables in DOCX are flattened to `a | b` text rows.
- A skill name can be split across two lines in a PDF, so matching should normalise whitespace first.
- Sample CVs are English-only and use simple layouts.