"""DOCX text extraction (paragraphs + tables + headers/footers, in document order)."""
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def _iter_block_text(doc):
    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, doc).text
        elif child.tag.endswith("}tbl"):
            for row in Table(child, doc).rows:
                cells, seen = [], set()
                for c in row.cells:  # merged cells repeat; skip duplicates
                    if id(c._tc) not in seen:
                        seen.add(id(c._tc))
                        cells.append(c.text.strip())
                yield " | ".join(x for x in cells if x)


def extract_docx(path):
    """Return (text, page_count, warnings). Raises on corrupted files."""
    doc = Document(str(path))
    warnings = []
    lines = list(_iter_block_text(doc))
    extra = []
    for s in doc.sections:
        for part in (s.header, s.footer):
            t = "\n".join(p.text for p in part.paragraphs).strip()
            if t:
                extra.append(t)
    if extra:
        lines = extra[:1] + lines + extra[1:]
        warnings.append("Header/footer text included")
    if doc.tables:
        warnings.append(f"{len(doc.tables)} table(s) flattened to 'a | b' rows")
    return "\n".join(lines), None, warnings  # DOCX has no fixed page count