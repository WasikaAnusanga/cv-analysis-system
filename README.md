# CV Analysis System

A group project for CV parsing, candidate information extraction, job description matching and interactive visualisation.

**Submission deadline:** 1 January 2027.

## Task groups

| Group | Members | Workspace |
|---|---:|---|
| Data Preparation & CV Parsing | 2 | `data/`, `src/cv_parser/` |
| NLP & Information Extraction | 2 | `src/information_extraction/` |
| JD Matching & Explainability | 2 | `src/matching/` |
| Web App & Visualisation | 2 | `app/` |
| System Testing & Evaluation | 1 | `tests/`, `evaluation/` |
| Final Report & Documentation | 1 | `docs/` |

## Setup

Create a virtual environment using `python -m venv .venv`, activate it, then run `python -m pip install -r requirements.txt`.

## Collaboration

- Work on your assigned module using a separate feature branch. Open a pull request for review before merging.
- Agree on module input/output formats before implementation. Technical groups jointly maintain `src/pipeline.py` and coordinate changes to shared configuration and dependencies.
- Add module notes, results and anonymised screenshots to `docs/` for final reporting.
- Use synthetic or appropriately anonymised CVs only in the repository. Never commit private CVs, personal information or API keys.

This is a starter repository. All implementation and evaluation remain to be completed.
