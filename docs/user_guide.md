# User Guide

## Setup

From the repository root, create a Python virtual environment, activate it and install the existing requirements. Windows example:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app/main.py
```

On macOS/Linux activate with `source .venv/bin/activate`. Open the local URL printed by Streamlit. See the [app README](../app/README.md) for full instructions.

## Demonstration using actual synthetic CV files

1. In **Analysis setup**, select **Upload a CV**.
2. Upload `data/sample_cvs/docx/C001_Software_Engineer.docx`, `data/sample_cvs/pdf/C002_Software_Engineer.pdf` and `data/sample_cvs/pdf/C004_Software_Engineer.pdf`.
3. Load the JD001 Software Engineer preset. Review the six required skills: Python, Java, SQL, Git, REST APIs, Object-Oriented Programming.
4. Choose **Analyze CV**. The expected required coverage for these actual files is 6/6 (100%), 3/6 (50%) and 5/6 (83.33%). C004's Git mentions learning and should remain not evidenced.
5. Use **Candidate Comparison** to see the table, grouped chart and evidence matrix; select **Candidate Details** for individual source excerpts and the reference context.
6. Export the batch JSON/CSV files or individual results and inspect the candidate ID, job ID, coverage, required/preferred skill evidence and warnings.
7. Use **Reset / clear inputs** to clear input and analysis state.

## Edge cases

Try the sample scanned image-only PDF or the corrupted PDF from `data/sample_cvs/edge_cases/`; review the status and warnings instead of interpreting missing text as skills absent. Unsupported extensions may be blocked by the uploader before parsing.

**Sample preview** uses mock data and is useful for interface exploration; it is not evaluation evidence. Use the synthetic files for a genuine demo. Never upload private candidate material for screenshots or public sharing.
