# NLP & Information Extraction (Part 2)

This module consumes the Part 1 parser dictionary (`docs/schemas/parsed_cv.schema.json`) and returns an evidence-based candidate profile (`docs/schemas/extracted_cv.schema.json`). It uses rule-based NLP in Python (regular expressions and a configurable skill lexicon), not a trained model. No new pip dependencies or spaCy model download is needed for extraction itself. The parser and tests use the repository's existing dependencies.

## Quick start

From the repository root, with your virtual environment active:

```bash
python scripts/run_parser.py
python scripts/run_extraction.py
python -m pytest tests/test_extraction.py -q
python scripts/check_extraction.py
```

The first command produces parser JSON in `data/processed/`. The second produces one profile per parsed CV in `outputs/extracted_cvs/`. The last command prints development-set metrics for the 20 synthetic labelled CVs. Use `python scripts/run_extraction.py data/processed/C001_Software_Engineer.json outputs/extracted_cvs` for a single file. These output directories are intentionally ignored by Git.

## Public interface

```python
from src.cv_parser import parse_cv
from src.information_extraction import extract_information

parsed = parse_cv("data/sample_cvs/docx/C001_Software_Engineer.docx")
profile = extract_information(parsed)
print(profile["skills"])
print(profile["skill_evidence"].get("Python", []))
```

The matching and app teams should import `extract_information(parsed_cv)`, check `profile["status"] == "success"`, and use `skills` (canonical strings) and `skill_evidence` (source excerpts). They should treat a missing skill as *not evidenced*, not as proof the person lacks it. This module does not receive a JD, calculate coverage, rank candidates, or make hiring decisions. No change is made to the shared `src/pipeline.py` until the team agrees on integration.

See [module documentation](../../docs/module_documentation/nlp_extraction.md), [example profile](../../docs/examples/extracted_cv_example.json), [JSON schema](../../docs/schemas/extracted_cv.schema.json) and `notebooks/02_information_extraction.ipynb`.
