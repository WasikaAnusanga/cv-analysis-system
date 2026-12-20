# Data Preparation & CV Parsing

Extracts text from PDF and DOCX CVs and prepares cleaned, sectioned text for the NLP & Information Extraction module.

## Supported input
| Format | Library | Notes |
|---|---|---|
| PDF (text-based) | PyMuPDF | Page count returned; scanned PDFs are reported as `empty` |
| DOCX | python-docx | Paragraphs, tables, headers and footers are read in document order |

Maximum file size: 10 MB. English-language CVs only.

## Usage
Run from the project root.

```python
from src.cv_parser import parse_cv, parse_files, parse_bytes, parse_folder

result = parse_cv("data/sample_cvs/docx/C001_Software_Engineer.docx")      # one file
results = parse_files(["a.pdf", "b.docx"])                                  # several files, unique candidate IDs guaranteed
result = parse_bytes(uploaded_file.getvalue(), uploaded_file.name)          # Streamlit upload (bytes)
results = parse_folder("data/sample_cvs", out_dir="data/processed")         # whole folder, one JSON per CV
```
Command line: `python scripts/run_parser.py data/sample_cvs data/processed`

The parse functions never raise an exception. Problems are returned with `status = "failed"` and a readable `error` message.

Candidate IDs: taken from the file name prefix (`C001_...`). Files without an ID get a generated one (`parse_files` / `parse_folder`: next free `C0xx`; single `parse_cv` / `parse_bytes`: stable hash such as `U3FA9C1`). Several files uploaded together should go through `parse_files` so IDs never collide.

## Output
Every result follows `docs/schemas/parsed_cv.schema.json`. Example output: `docs/examples/parsed_cv_example.json`

| Field | Meaning |
|---|---|
| candidate_id | From the file name prefix (e.g. `C001`), otherwise generated |
| status | `success`, `empty` (no extractable text) or `failed` |
| error | Reason when status is not `success` |
| raw_text / clean_text | Extracted text before and after cleaning |
| sections | header, summary, skills, experience, education, certifications, projects |
| warnings | Non-fatal issues, e.g. tables flattened or no skills section found |

## Processing steps
1. Check file type, size and readability.
2. Extract text (PyMuPDF or python-docx).
3. Clean text: unicode normalisation, bullet characters to `- `, hyphenated line breaks joined, whitespace collapsed.
4. Split into sections using common headings (e.g. "Technical Skills", "Work Experience", "Core Competencies"). A heading with content on the same line (`Skills: Python, SQL`) is also recognised for summary, skills, education, certifications and projects.

## Handled errors
| Case | Result |
|---|---|
| Unsupported file type (.txt, .png ...) | `failed`, "Unsupported file type" |
| Corrupted file | `failed`, "Could not read file ..." |
| Zero-byte file | `failed`, "File is empty" |
| Password-protected PDF | `failed`, "PDF is password protected" |
| Scanned / image-only PDF | `empty`, warning about OCR |

## Limitations
- No OCR. Scanned CVs cannot be read.
- DOCX tables are flattened to `a | b` text rows. Complex multi-column layouts may be read in the wrong order.
- Long PDF lines can wrap, so a skill name may be split across two lines. Normalise whitespace (`re.sub(r"\s+", " ", text)`) before matching.
- Section detection only recognises the headings listed in `text_preprocessing.py` (`SECTION_MAP`). Unknown headings stay inside the previous section.
- DOCX files have no page count (`page_count` is `null`).

## Tests
`python -m pytest -q`

The sample dataset is created by `python scripts/generate_dataset.py`. See `docs/data_dictionary.md`.