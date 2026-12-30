# CV Analysis System

A local, explainable recruitment-support application that extracts structured information from CVs, compares explicitly evidenced skills with reviewer-confirmed job requirements, and presents the results in an interactive Streamlit dashboard.

**Group project — Gamage Recruiters**  
**Submission deadline:** 1 January 2027  
**Scope:** English-language text-based PDF and DOCX files, synthetic evaluation data and human review.

## Features

- Upload multiple PDF/DOCX CVs (up to 10 MB per file), validate them individually and handle empty, unreadable, scanned and unsupported inputs.
- Extract skills, education, work experience, certifications and evidence excerpts using deterministic rules and a configurable skill dictionary.
- Load sample job descriptions or manually confirm required/preferred skills and reference criteria.
- Match canonicalised skills and display required and preferred skill coverage, not-evidenced requirements and supporting excerpts.
- Compare CVs in tables, charts and a skill evidence matrix, and inspect individual candidate details.
- Download evidence-labelled individual or batch reports in JSON or CSV.

**Important:** Coverage is a description of documented skill evidence, not a candidate suitability score. Not evidenced does not mean the candidate lacks the skill. The application does not make hiring decisions.

## Architecture

```mermaid
flowchart LR
    A[PDF / DOCX upload] --> B[CV parser]
    B --> C[Rule-based extraction]
    D[Reviewer-confirmed JD skills] --> E[Canonical skill matching]
    C --> E
    C --> F[Explainability]
    E --> F
    F --> G[Streamlit review and exports]
```

The live application orchestrates these modules in `app/main.py` and `app/adapter.py`. It does not use the incomplete `src/pipeline.py` example.

## Installation and usage

Use Python 3.10+ (verification used Python 3.12.16). Run commands from the repository root.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app/main.py
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app/main.py
```

Open the URL printed by Streamlit (normally http://localhost:8501). No API key or trained model is required by the implemented parsing, extraction, matching and explainability path.

1. Select **Upload a CV** (or **Sample preview** for illustrative mock data).
2. Upload one or more synthetic CVs from `data/sample_cvs/`.
3. Load a sample JD preset, or enter the role details and confirm required and preferred skills. Free-text job description is reference-only, not automatically interpreted into requirements.
4. Click **Analyze CV**.
5. Review coverage, evidence, gaps, warnings and reference context. For batches, use Candidate Comparison and Candidate Details.
6. Download CSV or JSON evidence reports. Reset inputs when finished.

For a concrete demonstration, load JD001 (Software Engineer) and upload C001, C002 and C004 from the sample folders. Their expected required coverage is 100%, 50% and 83.33%, respectively.

## Repository layout

| Path | Purpose |
|---|---|
| `data/sample_cvs/`, `data/job_descriptions/` | Synthetic fixtures and role presets |
| `data/metadata/` | Candidate and job metadata, extraction and matching ground truth, accepted aliases |
| `src/cv_parser/` | PDF/DOCX parsing, cleaning, sections, validation |
| `src/information_extraction/` | Rule-based candidate profiles and source evidence |
| `src/matching/`, `src/explainability/` | Confirmed requirement comparison and evidence reports |
| `app/` | Streamlit UI, integration adapter, presentation helpers and app tests |
| `scripts/` | Dataset generation, batch parsing/extraction and development checks |
| `config/` | Skill dictionary and configuration |
| `tests/` | Parser, dataset, extraction, matching and explainability tests |
| `evaluation/` | Evaluation scaffolding; standalone scripts remain placeholders |
| `docs/` | Specification, schemas, data dictionary, architecture, report and audit evidence |

## Validation and evaluation

Run the supplied tests and development-set audits:

```bash
python -m pytest -q
python scripts/run_parser.py
python scripts/run_extraction.py
python scripts/check_extraction.py
python docs/evidence/reproduce_matching_audit.py
```

The documentation-stage run on the supplied archive produced these results:

| Check | Result |
|---|---:|
| Automated tests (repository and app) | 214 passed |
| Parser status agreement | 25/25 |
| Successful text CVs | 20/20 |
| Extraction: raw skill precision / recall / F1 | 100% / 99.06% / 99.53% |
| Extraction: canonicalised skill P / R / F1 | 100% / 100% / 100% |
| Required-skill matching P / R / F1 | 100% / 100% / 100% |
| Labelled CV–JD pair sets and coverage agreement | 32/32 |
| Evidenced required-skill matches with excerpts | 99/99 |

The extraction scores use 20 synthetic CVs; matching uses 32 labelled pairs drawn from those CVs, not 32 independent CVs. The fixtures were used in development. Results do not establish performance on unseen, real-world CVs. The raw extraction difference is C001's GitHub label: the dictionary canonicalises GitHub to Git.

See [evaluation findings](docs/evaluation_findings.md), [audit evidence](docs/evidence/), and [final report](docs/final_report/CV_Analysis_System_Final_Report.pdf).

## Team work allocation

| Task group | Members |
|---|---:|
| Data Preparation & CV Parsing | 2 |
| NLP & Information Extraction | 2 |
| JD Matching & Explainability | 2 |
| Web App & Visualisation | 2 |
| System Testing & Evaluation | 1 |
| Final Report & Documentation | 1 |
| **Total** | **10** |

Team: Wasika, Himandi, Tharindu, Bhagya, Anjali, Ravindu, Nimeshi, Abdullah, Thisuri, Pramod.

## Limitations and follow-up

- English-only, text-based documents; no OCR. Complex or novel layouts, unusual headings and out-of-dictionary skills may be missed.
- Education, certifications and experience are extracted as stated, not authenticated. Ambiguous context and dates may need manual review.
- Non-success CVs require manual review; do not treat 0 coverage from a processing failure as evidence of lack of qualifications.
- `src/pipeline.py` references undefined inputs and is not importable; `tests/test_pipeline.py` and both standalone `evaluation/evaluate_*.py` are placeholders. The app uses its own integrated path, tested by Streamlit AppTest. Consolidate a public pipeline and formal independent evaluation before production use.
- Use only synthetic or authorised de-identified records in version control. Exports and excerpts can contain sensitive data from real uploads.

## Documentation

- [Project specification](docs/project_specification.pdf)
- [Documentation index](docs/README.md)
- [Data dictionary](docs/data_dictionary.md)
- [System architecture](docs/system_architecture.md)
- [User guide](docs/user_guide.md)
- [Evaluation findings](docs/evaluation_findings.md)
- [Final report](docs/final_report/CV_Analysis_System_Final_Report.pdf)
