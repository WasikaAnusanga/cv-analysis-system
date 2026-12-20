"""PDF text extraction using PyMuPDF."""
try:
    import pymupdf  # PyMuPDF >= 1.24.3
except ImportError:  # older PyMuPDF versions
    import fitz as pymupdf

MIN_CHARS_PER_DOC = 50  # below this we treat the PDF as scanned/image-only


class PasswordProtectedError(Exception):
    pass


def extract_pdf(path):
    """Return (text, page_count, warnings). Raises on corrupted / encrypted files."""
    warnings = []
    with pymupdf.open(str(path)) as doc:
        if doc.needs_pass:
            raise PasswordProtectedError("PDF is password protected")
        pages = [p.get_text("text", sort=True) for p in doc]
        n = len(pages)
        text = "\n\n".join(pages)
        if len(text.strip()) < MIN_CHARS_PER_DOC:
            warnings.append("Little or no extractable text - file may be a scanned/image PDF (OCR not supported)")
        blank = [i + 1 for i, t in enumerate(pages) if not t.strip()]
        if blank and len(text.strip()) >= MIN_CHARS_PER_DOC:
            warnings.append(f"Blank pages without text: {blank}")
    return text, n, warnings