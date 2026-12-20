"""Main entry point of the CV parser: parse_cv() / parse_files() / parse_bytes() / parse_folder()."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from .docx_parser import extract_docx
from .pdf_parser import extract_pdf
from .text_preprocessing import clean_text, split_sections

MAX_FILE_MB = 10
EXTRACTORS = {".pdf": ("pdf", extract_pdf), ".docx": ("docx", extract_docx)}


def _result(cid, path, fmt, status, error=None, pages=None, raw="", clean="", sections=None, warnings=None):
    return {
        "candidate_id": cid, "source_file": Path(path).name, "file_format": fmt,
        "status": status, "error": error, "page_count": pages, "raw_text": raw,
        "clean_text": clean, "sections": sections or {}, "warnings": warnings or [],
    }


def id_from_filename(path):
    """C001_Software_Engineer.docx -> 'C001'; returns None when the name has no ID prefix."""
    m = re.match(r"^(C\d{3,})", Path(path).stem, re.I)
    return m.group(1).upper() if m else None


def hashed_id(path):
    """Stable fallback ID for a single unnamed file, e.g. 'U3FA9C1' (unique per file name)."""
    return "U" + hashlib.sha1(Path(path).name.encode("utf-8")).hexdigest()[:6].upper()


def assign_candidate_ids(paths):
    """Return one unique ID per path. Uses the file-name ID (C001...) when present and not
    already taken, otherwise the next free sequential ID (C001, C002, ...)."""
    paths = list(paths)
    ids, used = [None] * len(paths), set()
    for i, p in enumerate(paths):
        cid = id_from_filename(p)
        if cid and cid not in used:
            ids[i] = cid
            used.add(cid)
    n = 1
    for i in range(len(paths)):
        if ids[i] is None:
            while f"C{n:03d}" in used:
                n += 1
            ids[i] = f"C{n:03d}"
            used.add(ids[i])
    return ids


def parse_cv(path, candidate_id=None):
    """Parse one CV. Never raises: failures are returned with status='failed'.
    For several files use parse_files(), which guarantees unique candidate IDs."""
    path = Path(path)
    cid = candidate_id or id_from_filename(path) or hashed_id(path)
    ext = path.suffix.lower()
    if ext not in EXTRACTORS:
        return _result(cid, path, "unsupported", "failed", f"Unsupported file type '{ext}'. Use PDF or DOCX.")
    fmt, extractor = EXTRACTORS[ext]
    try:
        if not path.exists():
            return _result(cid, path, fmt, "failed", "File not found")
        if path.stat().st_size == 0:
            return _result(cid, path, fmt, "failed", "File is empty (0 bytes)")
        if path.stat().st_size > MAX_FILE_MB * 1024 * 1024:
            return _result(cid, path, fmt, "failed", f"File larger than {MAX_FILE_MB} MB")
        raw, pages, warnings = extractor(path)
    except Exception as e:  # corrupted, encrypted, etc.
        return _result(cid, path, fmt, "failed", f"Could not read file: {type(e).__name__}: {e}")
    clean = clean_text(raw)
    if not clean:
        return _result(cid, path, fmt, "empty", "No extractable text found", pages, raw, "", {}, warnings)
    sections = split_sections(clean)
    if "skills" not in sections:
        warnings.append("No 'skills' section detected")
    return _result(cid, path, fmt, "success", None, pages, raw, clean, sections, warnings)


def parse_files(paths):
    """Parse several files (e.g. a multi-file upload) with guaranteed unique candidate IDs."""
    paths = list(paths)
    return [parse_cv(p, candidate_id=cid) for p, cid in zip(paths, assign_candidate_ids(paths))]


def parse_bytes(data, filename, candidate_id=None):
    """Parse an uploaded file held in memory (e.g. Streamlit's uploaded_file.getvalue())."""
    suffix = Path(filename).suffix
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        r = parse_cv(tmp, candidate_id=candidate_id or id_from_filename(filename) or hashed_id(filename))
    finally:
        os.remove(tmp)
    r["source_file"] = Path(filename).name
    return r


def parse_folder(folder, out_dir=None):
    """Parse every file under folder (recursively); optionally write one JSON per CV."""
    files = sorted(p for p in Path(folder).rglob("*") if p.is_file() and p.name != ".gitkeep")
    results = parse_files(files)
    if out_dir:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        for f, r in zip(files, results):
            (Path(out_dir) / f"{f.stem}.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    return results