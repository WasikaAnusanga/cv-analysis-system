# Web App & Visualisation (Streamlit Dashboard)

Interactive Streamlit interface for the **CV Analysis System** (`app/main.py`). It integrates local CV parsing (`src/cv_parser`), NLP information extraction (`src/information_extraction`), reviewer-confirmed job description matching (`src/matching`), and evidence-based explainability (`src/explainability`).

## Features

- **Sample preview & local CV upload:** Inspect an illustrative mock dashboard before uploading files, or switch to **Upload a CV** to upload one or more `.pdf` / `.docx` files (up to 10 MB per file).
- **Per-file validation & edge-case handling:** Unsupported extensions, empty files, oversized files, corrupted PDFs, and scanned image-only PDFs are flagged individually without stopping other files in the same batch.
- **JD entry & sample JD presets:** Load one of the synthetic sample job descriptions (`JD001`–`JD005` in `data/job_descriptions/`) or enter/edit confirmed required skills, preferred skills, minimum experience, education requirements, and preferred certifications manually.
- **Candidate summaries & evidence:** View structured candidate overview cards, skill pills (`Confirmed`, `Evidence found`, `Not evidenced`), JD reference context comparisons, parsing warnings, and expandable CV excerpt cards per skill.
- **Multi-CV comparison & charts:** When two or more CVs are analyzed together, the dashboard provides:
  - A **Candidate Comparison** tab with a side-by-side summary table, a grouped Plotly coverage comparison chart, and a skill-by-candidate evidence matrix.
  - A **Candidate Details** tab with a candidate selector to inspect any individual CV's full evidence report.
- **CSV & JSON exports:** Download evidence-labeled JSON and CSV reports for individual candidates or the entire analyzed batch.

> **Decision-support guardrail:** Skill coverage reports `evidenced required skills / confirmed required skills` (or `N/A` when no required skills are confirmed). It is descriptive decision support only — **not** a suitability score, ranking, or automated hiring decision.

---

## Setup Instructions

Run all commands from the repository root (`cv-analysis-system/`).

### 1. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If `python` is not on your `PATH`, use `py -m venv .venv` or your local Python 3.10+ executable.)*

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Launch the Streamlit web app

```bash
python -m streamlit run app/main.py
```

The app will open in your browser (by default at `http://localhost:8501`).

---

## User Guide

1. **Choose an Analysis Source (Sidebar):**
   - **Sample preview:** Uses illustrative mock candidate data (`app/mock_data.py`) so you can test the UI and charts without uploading real CVs.
   - **Upload a CV:** Lets you upload one or more text-based `.pdf` or `.docx` CVs for local parsing and extraction.
2. **Enter or Load Job Description Criteria (Sidebar):**
   - Optionally select a preset from **Load sample JD preset (optional)** to prefill the form from `data/job_descriptions/`.
   - Review and edit **Job title**, **Required skills**, **Preferred skills**, **Minimum experience years**, **Education requirements**, and **Preferred certifications**.
   - Note: The **Job description** text area is kept for reviewer reference only; matching runs strictly on the reviewer-confirmed skills and criteria fields.
3. **Run Analysis:**
   - Click **Analyze CV** to parse, extract, match, and render the dashboard.
   - Use **Reset / clear inputs** at the top of the sidebar at any time to clear uploaded files and form fields.
4. **Review Results & Comparison Views:**
   - **Single CV:** Inspect the **Candidate overview**, **JD Matching coverage** cards and Plotly bar chart, skill pills, **JD reference context** table, and **Explainability report** expanders.
   - **Multiple CVs:** Use **Candidate Comparison** for the batch summary table, grouped coverage chart, and skill evidence matrix; switch to **Candidate Details** to inspect individual CV evidence quotes.
5. **Export Results:**
   - Click **Download ... JSON** or **Download ... CSV** to export either a single candidate's evidence report or the full batch report (`batch_evidence_report.json` / `batch_evidence_report.csv`).

---

## Testing

Run the web app unit and UI flow tests (`pytest` + Streamlit `AppTest`):

```bash
python -m pytest app/tests/
```

---

## Known Limitations

- Supports English-language, text-based `.pdf` and `.docx` files up to 10 MB; scanned image-only PDFs (without OCR) and password-protected/corrupted files cannot be extracted and are flagged for manual review.
- An unlisted or `not_evidenced` skill only means the skill was not detected in the extracted CV text; it does not prove the candidate lacks that skill.
- Always keep real or private CVs out of version control; use synthetic or de-identified samples (such as `data/sample_cvs/`) when testing or taking screenshots.
