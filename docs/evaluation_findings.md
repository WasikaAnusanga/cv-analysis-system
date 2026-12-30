# Evaluation Findings

## Scope and method

The documentation-stage audit was performed on the supplied project snapshot. It uses the 20 synthetic text CVs, five edge-case files and five JD presets included in the archive. The 32 labelled pairs (20 own-role and 12 cross-role) refer to the same 20 CVs, and all fixtures are development data; no independent held-out set was provided.

Run the existing parser/extraction scripts and `scripts/check_extraction.py` for extraction micro-metrics. For matching, the documentation audit parses the actual fixture files, extracts their profiles, passes each pair to the real application adapter, and compares canonical required-skill and gap sets against CSV labels. This avoids feeding ground truth as the candidate profile. The full repository/app test suite was also run.

## Results

| Parser status | Count | Expected behaviour |
|---|---:|---|
| Success | 20 | Extract text/profile |
| Empty | 1 | Image-only scanned PDF; no OCR |
| Failed | 4 | Corrupted PDF, zero-byte DOCX, unsupported TXT, password-protected PDF |
| Status agreement | 25/25 | All fixture expectations matched |

Micro-averaged development extraction results:

| Field | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Raw skills | 105 | 0 | 1 | 100% | 99.06% | 99.53% |
| Canonical skills | 105 | 0 | 0 | 100% | 100% | 100% |
| Education (degree, institution) | 20 | 0 | 0 | 100% | 100% | 100% |
| Experience (title, company, years) | 15 | 0 | 0 | 100% | 100% | 100% |
| Certifications | 10 | 0 | 0 | 100% | 100% | 100% |

Total evidenced experience years matched the labels for 20/20 CVs. C001's GitHub label is merged into Git under the provided canonicalisation policy; the raw result retains this one false negative.

| Matching outcome | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Evidenced required skills | 99 | 0 | 0 | 100% | 100% | 100% |
| Not-evidenced required skills | 93 | 0 | 0 | 100% | 100% | 100% |

All 32 pairs had exact required/gap sets and correct coverage; the 192 required-skill judgements comprised 99 evidenced and 93 not evidenced. All 99 matched required items had available evidence excerpts in explainability outputs; excerpt presence is not independent semantic verification. Preferred-skill correctness was not independently labelled or scored.

Automated test run: **214 passed in 15.55 seconds**, including repository tests and Streamlit AppTest flows. Python 3.12.16; PyMuPDF 1.26.6; python-docx 1.2.0; Streamlit 1.69.0; Plotly 7.3.0; pytest 9.2.0. The empty pipeline test file adds no test coverage for the standalone example.

## Evidence and reproduction

- [Test log](evidence/pytest_results.txt)
- [Extraction metrics (existing script output)](evidence/extraction_metrics.json)
- [Parser statuses by file](evidence/parser_status_results.csv)
- [All 32 CV–JD pair results](evidence/matching_pair_results.csv)
- [Matching summary](evidence/matching_audit_summary.json)
- [Example analysis output](evidence/example_analysis_results.json)
- [Audit script](evidence/reproduce_matching_audit.py)

From the project root:

```bash
python -m pytest -q
python scripts/run_parser.py
python scripts/run_extraction.py
python scripts/check_extraction.py
python docs/evidence/reproduce_matching_audit.py
```

The last command regenerates parser/matching audit CSVs and JSON within the documentation evidence folder. Run only against the supplied synthetic fixtures.

## Interpretation

Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 is their harmonic mean. Micro aggregation sums counts before computing the metrics. Exact pair agreement is distinct from a micro-averaged skill result.

The measurements establish behaviour on the supplied synthetic data, not real hiring quality, generalisation, demographic fairness or verified candidate competence. Separate independently labelled unseen documents, complex layouts and ambiguous skills are needed for external validation. Standalone evaluation scripts remain placeholders; the independent shared pipeline is not implemented. The actual Streamlit integration is tested via app tests and the full synthetic adapter audit.
