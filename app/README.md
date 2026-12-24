# Web App & Visualisation

The app is a local Streamlit prototype. It defaults to a clearly marked sample preview so the visualisation can be inspected before the matching module is ready. Uploaded CVs are passed to the existing parser and information extractor; required skills are entered explicitly and compared against extracted, evidence-backed skill names by `adapter.py`.

The adapter reports evidence coverage only. It does not calculate accuracy, candidate suitability, or ranking. An unlisted or unevidenced skill is not proof that a candidate lacks that skill. The job description field is for reference and is not parsed by this prototype. The dashboard includes evidence-labeled JSON and CSV downloads of the current view.

## Run locally

From the repository root, using the `CV` Conda environment:

```powershell
C:\conda_envs\CV\python.exe -m streamlit run app\main.py
```

The environment needs the dependencies in the repository's `requirements.txt`, including Streamlit and Plotly. The upload view accepts PDF and DOCX files up to the parser's 10 MB limit and displays warnings for unsupported, empty, or unsuccessful files.
