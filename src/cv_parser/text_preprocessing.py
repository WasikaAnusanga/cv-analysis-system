"""Text cleaning and section splitting for parsed CV text."""
import re
import unicodedata

BULLETS = "•●▪■◦○·–▪►➢✓"
SECTION_MAP = {
    "summary": ["summary", "professional summary", "profile", "career objective", "objective", "about me"],
    "skills": ["skills", "technical skills", "key skills", "core skills", "core competencies", "skills & tools"],
    "experience": ["experience", "work experience", "professional experience", "employment history", "work history"],
    "education": ["education", "academic background", "academic qualifications", "education & training"],
    "certifications": ["certifications", "certificates", "licenses & certifications", "courses & certifications"],
    "projects": ["projects", "academic projects", "personal projects"],
}
_HEADING_LOOKUP = {v: k for k, vs in SECTION_MAP.items() for v in vs}


def clean_text(text: str) -> str:
    """Normalise unicode, bullets, whitespace and broken line wraps."""
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"[\u200b\u200c\u200d\ufeff\x00]", "", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    # bullet characters at line start -> "- "
    text = re.sub(rf"(?m)^[ \t]*[{re.escape(BULLETS)}][ \t]*", "- ", text)
    # re-join words hyphenated across a line break: "develop-\nment" -> "development"
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _heading_key(line: str):
    norm = re.sub(r"[:\-–_*#\s]+$", "", line.strip().lower())
    norm = re.sub(r"^[#*\s]+", "", norm)
    return _HEADING_LOOKUP.get(norm)


INLINE_OK = {"summary", "skills", "education", "certifications", "projects"}  # "Skills: Python, SQL" on one line


def _inline_heading(line: str):
    """'Skills: Python, SQL' -> ('skills', 'Python, SQL'); None if the line is not of that form."""
    head, sep, rest = line.partition(":")
    if sep and rest.strip() and len(head) <= 30:
        key = _heading_key(head)
        if key in INLINE_OK:
            return key, rest.strip()
    return None


def split_sections(clean: str) -> dict:
    """Split cleaned text into canonical sections. Text before the first heading -> 'header'."""
    sections, current, buf = {}, "header", []

    def flush():
        if buf:
            sections[current] = (sections.get(current, "") + "\n" + "\n".join(buf)).strip()

    for line in clean.split("\n"):
        key = _heading_key(line) if 0 < len(line.strip()) <= 40 else None
        inline = None if key else _inline_heading(line)
        if key:
            flush()
            current, buf = key, []
        elif inline:
            flush()
            current, buf = inline[0], [inline[1]]
        else:
            buf.append(line)
    flush()
    return {k: v for k, v in sections.items() if v}