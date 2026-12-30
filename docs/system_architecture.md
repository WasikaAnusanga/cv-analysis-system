# System Architecture

## Implemented pipeline

The active Streamlit path integrates the modules through `app/main.py` and `app/adapter.py`, not `src/pipeline.py`.

```mermaid
flowchart TD
    A[PDF/DOCX files] --> B[parse_bytes / parse_cv]
    B --> C[Parser JSON: clean text, sections, status]
    C --> D[extract_information]
    D --> E[Profile JSON: canonical skills and evidence]
    J[JD preset or confirmed form criteria] --> F[match_candidate_to_jd]
    K[Skill dictionary and accepted aliases] --> D
    K --> F
    E --> F
    E --> G[build_explainability_report]
    F --> G
    G --> H[Streamlit individual and comparison views]
    H --> I[CSV / JSON export]
```

## Components and contracts

| Component | Input | Output / responsibility |
|---|---|---|
| `src/cv_parser` | File path or bytes | Status, raw/clean text, candidate ID, canonical sections, warnings; [schema](schemas/parsed_cv.schema.json) |
| `src/information_extraction` | Parser dictionary | Structured skill, education, experience and certification values, source evidence; [schema](schemas/extracted_cv.schema.json) |
| `src/matching` | Extracted profile + reviewer-confirmed JD + aliases | Evidenced/not-evidenced required and preferred skills, coverage, reference context, warnings |
| `src/explainability` | Matching result + extraction evidence | Evidence per matched skill, gap explanations and human-readable summary |
| `app/adapter.py` | Profile and confirmed criteria | Normalised evidence mapping and combined matching/explainability results |
| `app/main.py` | Uploaded CVs or mock sample + form fields | Per-file validation, ID assignment, caching within session, dashboards and exports |
| `app/components/presentation.py` | Analysis records | Comparison rows, charts, skill matrix, warning display and CSV serialisation |

## Matching definition

Required skill coverage = number of canonical confirmed required skills evidenced in the CV / number of canonical confirmed required skills. Duplicate aliases are normalised and deduplicated. Preferred coverage is separate. Empty confirmed lists produce N/A. Education, experience and certifications are reference context, not components of a composite suitability score. A failed or empty CV may have numeric zero coverage internally when requirements exist; manual review is necessary.

The JD free-text field is reviewer reference only. Required and preferred skills are taken from the confirmed criteria, not inferred from the free text. Skill matching uses dictionary normalisation and set membership, not semantic embeddings, ML ranking or an LLM.

## Data and privacy

The repository fixtures are synthetic. Parser/extraction outputs and raw uploaded documents may contain personal data and need access control, retention and disclosure policies outside this prototype. Do not commit real CVs or exports. Supporting text is an excerpt of the source, not independent verification.

## Integration status

The live app path is implemented. The standalone `src/pipeline.py` example references undefined `matching_result` and `extracted_cv`; importing it raises NameError. `tests/test_pipeline.py` and `evaluation/evaluate_extraction.py` / `evaluate_matching.py` are placeholders. The documentation-stage audit uses the real application adapter and the module APIs directly; it does not modify these files.
