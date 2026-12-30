# Streamlit Screenshot Evidence

The PNGs in this folder are actual browser captures of the supplied Streamlit app running locally, not mockups. The screenshot session used **Upload a CV**, the synthetic JD001 Software Engineer preset and three supplied CVs (C001 DOCX, C002 PDF, C004 PDF). No real candidate data was uploaded.

| File | Evidence |
|---|---|
| [01_upload_and_jd.png](01_upload_and_jd.png) | Three selected files and JD001 form before analysis |
| [02_candidate_comparison.png](02_candidate_comparison.png) | All 3 processed successfully, comparison table, grouped chart and part of the evidence matrix (scroll for all rows) |
| [03_candidate_details.png](03_candidate_details.png) | C001's structured profile and 100% required / 50% preferred coverage |
| [04_explainability.png](04_explainability.png) | Confirmed/evidenced/not-evidenced pills, JD reference context and expanded Python source excerpts |

The UI rounds 83.33% to 83% in the table. Underlying required coverage is 5/6. See the [matching audit](../evidence/matching_pair_results.csv). Screenshots demonstrate the application path; they do not establish accuracy on independent data.

To reproduce, follow the [user guide](../user_guide.md).
