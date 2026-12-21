# Part 2: NLP & Information Extraction

## Purpose and handoff

Part 1 already provides `candidate_id`, `status`, `error`, `clean_text`, `sections`, and other parser fields. `extract_information(parsed_cv)` consumes that dictionary and returns a JSON-serializable profile. It does not re-parse PDF/DOCX files. The output schema is `docs/schemas/extracted_cv.schema.json`. This is a proposed Part 2 handoff contract; agree on it with the JD matching and app groups before merging.

## Implementation sequence

1. Inspect `docs/data_dictionary.md`, `docs/schemas/parsed_cv.schema.json`, `data/metadata/accepted_skill_forms.json` and the example parsed CV. Run `python scripts/run_parser.py` and inspect one file in `data/processed/`.
2. Populate `config/skills_dictionary.json` with the accepted skill forms, required/preferred skills from all five JDs, and sample vocabulary (e.g. MySQL). Canonical keys are output names, arrays are known aliases. Keep keys consistent with the other teams. This is a finite lexicon, not a list of skills a particular candidate has. No extraction code reads the ground truth labels or JDs at runtime.
3. `skill_extractor.py` compiles case-insensitive regexes with token boundaries, matches aliases across whitespace (including line breaks), suppresses overlapping matches, filters common learning/negation contexts, deduplicates canonical names, and preserves verbatim cleaned-text excerpts. Search skills, summary, experience, projects; do not infer a skill from a job title, degree or credential alone.
4. `education_extractor.py` looks for degree indicators in the education section and associates nearby institution and date lines or pipe-separated table fields. Missing institution/date values remain null.
5. `experience_extractor.py` identifies common role headings, company and date lines or pipe-separated fields. For explicit start/end months, count inclusive calendar months and take their union across jobs to avoid double-counting overlaps. If full intervals are unavailable, use an explicitly stated total duration when recognised. Keep uncertain durations null. A successful CV with no extracted work entries/experience section and no stated duration gets 0 *evidenced* years; this is not a statement that the candidate has never worked. Failed/empty CVs have null duration.
6. `certification_extractor.py` extracts listed credentials, removes the dataset-specific `(Synthetic Sample Credential)` suffix only from the normalized name, skips simple missing/learning entries, deduplicates, and retains original text. It does not authenticate credentials.
7. `extractor.py` combines the four extractors, preserves parser ID/status/error/warnings, adds extraction warnings for missing fields, and skips unsuccessful parses. `__init__.py` exposes the public function.
8. `scripts/run_extraction.py` converts parser JSON to structured profile JSON. The notebook demonstrates the same interface. `tests/test_extraction.py` tests the rules, schema, and real parser handoff on the supplied synthetic sample files. `scripts/check_extraction.py` checks the supplied extraction labels for development feedback (not independent evaluation).

## Output fields

| Field | Meaning |
|---|---|
| `candidate_id`, `source_file` | Identity and filename passed through from parser |
| `status`, `error`, `warnings` | Processing state and diagnostic information; only success profiles should be compared |
| `skills` | Unique canonical skill strings |
| `skill_evidence` | Map from each skill to a list of `{section, text}` excerpts |
| `education` | List of `{degree, institution, dates, evidence}` |
| `experience` | List of `{job_title, company, dates, years, evidence}` |
| `total_experience_years` | Evidenced duration in years, or null when unknown/failed; not a suitability score |
| `total_experience_evidence` | Source date/duration excerpts used to calculate the total |
| `certifications` | Unique normalized listed credential names |
| `certification_evidence` | Map from each credential to source excerpts |

An evidence entry contains the canonical parser section name and a text excerpt present in that section. It is not a verified claim about the candidate. Dates are copied from CV text; values of years are calculated only by the documented rule. Empty lists mean no entries extracted. The header and complete raw CV are not copied. Evidence and filenames could still include personal information in real uploads; do not publish them or commit them to Git.

## Example handoff to the matching group

```python
from src.cv_parser import parse_cv
from src.information_extraction import extract_information

profile = extract_information(parse_cv("data/sample_cvs/docx/C001_Software_Engineer.docx"))
if profile["status"] == "success":
    canonical_skills = profile["skills"]
    python_evidence = profile["skill_evidence"].get("Python", [])
```

The next group is responsible for reviewer-confirmed required skills and coverage. Neither this module nor its tests rank candidates.

## Verification and dataset decisions

Commands (repository root):

```bash
python scripts/run_parser.py
python scripts/run_extraction.py
python -m pytest tests/test_extraction.py -q
python -m pytest -q
python scripts/check_extraction.py
```

The supplied dataset has 20 text-based CVs, 5 invalid/edge-case CVs and 32 CV-JD labelled pairs. The 20 CVs were used to develop and check the extraction rules. The 32 pairs are for matching, not 32 independent extraction CVs. At implementation time, 20 parsed and extracted successfully, 1 was empty, and 4 failed parsing (handled without extraction). After the context-filter review fixes, Part 2 tests: 87 passed (including 25 parser-handoff cases and 27 new regression cases). Entire current repository test suite: 184 passed. The parser/extraction batch and development metrics were rerun; the measured metrics were unchanged. See `nlp_development_results.json` for measured micro-averaged results.

The existing `accepted_skill_forms.json` maps GitHub to Git, but C001's extraction ground truth lists both Git and GitHub separately. This implementation follows the accepted-form canonical policy: one Git entry, evidence can contain both aliases. The metrics script reports both exact raw labels and normalized labels; it never alters the source labels. Raw skill precision 1.0, recall 0.9906, F1 0.9953; normalized skill precision, recall and F1 1.0. Education, experience and certification exact-entry development scores are 1.0; total years matches 20/20. These are development-set results only, not evidence of performance on unseen CVs. Confirm the canonicalization policy with the dataset and matching teams. No claim is made about end-to-end matching metrics, which belong to the next groups.

## Context-filter review fixes

- Bare “learning” is distinguished from compound terms such as Machine Learning, Deep Learning, reinforcement learning and e-learning. Explicit learning cues still suppress unacquired skills. Wrapped learning phrases and unfinished cues are tested.
- “Without” suppresses skills only when followed by a recognized absence phrase (e.g. “without prior experience in”), not ordinary phrases such as “without supervision”. Direct or differently phrased negation outside the recognized patterns can still be missed.
- The notebook is distributed with cleared outputs and execution counts. Clear outputs again before committing any locally executed notebook.

## Limitations and recommended next tests

- Skills outside the configurable dictionary are not extracted. Synonyms are curated rather than learned, and context rules can misinterpret complex negation, hypothetical statements, ambiguous acronyms or text spread across several lines. A positive mention is not proficiency verification.
- The extractor relies on Part 1's recognized English section headings and line order; it may miss information in novel headings, unstructured CVs, multi-column layouts, or malformed tables. No OCR or multilingual support.
- Education/experience/certification parsing uses simple line heuristics. New role-title vocabulary, wrapped names, dates separated from the relevant entry, issuer/date sublines, nonstandard qualifications, and complicated employment descriptions may not parse accurately. Education and credentials are not verified or assumed completed simply because listed. Year-only and ongoing date ranges retain the original dates but do not yield a calculated duration; a stated summary duration may be used as a fallback. A duration with no known end is not guessed.
- No sensitive attributes are extracted as matching features. Supporting snippets may contain incidental private text and must be reviewed before sharing. Use synthetic or authorized de-identified CVs only in the shared repo.
- The evaluation group should test independently labelled, unseen CVs (including alternate layouts, aliases and negation) and review disagreements before relying on results.

## Deliverables and submission

- Four extractor modules, shared helpers and orchestration (`src/information_extraction/`).
- Skill dictionary (`config/skills_dictionary.json`).
- Structured JSON schema and a synthetic example (`docs/schemas/extracted_cv.schema.json`, `docs/examples/extracted_cv_example.json`).
- Unit and parser-handoff tests (`tests/test_extraction.py`).
- Batch runner, development check, notebook, and this documentation.

Create a feature branch, run the commands above, include screenshots of notebook/terminal outputs in the final-report materials if required, commit only the Part 2 source/docs/tests (not generated private CVs), and open a PR. Agree on `src/pipeline.py` integration with the other groups. The repository's Part 1 files and shared matching/app placeholders are deliberately unchanged.
