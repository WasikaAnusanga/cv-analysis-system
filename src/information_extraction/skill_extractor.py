"""Dictionary-based NLP: case-insensitive phrase matching with exact source evidence."""
import json
import re
from functools import lru_cache
from pathlib import Path

from .common import evidence, non_evidence

DICTIONARY_PATH = Path(__file__).resolve().parents[2] / "config" / "skills_dictionary.json"
SKILL_SECTIONS = ("skills", "summary", "experience", "projects")
# Match complete tokens; do not confuse Java with JavaScript or SQL with MySQL.


@lru_cache(maxsize=1)
def _patterns():
    dictionary = json.loads(DICTIONARY_PATH.read_text(encoding="utf-8"))
    patterns = []
    for canonical, aliases in dictionary.items():
        for alias in dict.fromkeys([canonical, *aliases]):
            phrase = r"\s+".join(re.escape(word) for word in alias.split())
            pattern = re.compile(r"(?<![\w+#])" + phrase + r"(?![\w+#])", re.I)
            patterns.append((canonical, pattern))
    return patterns


def _context(text, start, end):
    """Return line excerpt(s) covering the match, including a wrapped phrase."""
    left = text.rfind("\n", 0, start) + 1
    right = text.find("\n", end)
    right = len(text) if right < 0 else right
    excerpt = text[left:right]
    # Use the local clause before the match for learning/negation detection.
    prefix = text[left:start]
    clause = re.split(r"[.!?;]|\b(?:but|however)\b", prefix, flags=re.I)[-1]
    # Carry an unfinished cue across a wrapped list, or reconnect a wrapped
    # compound such as "Machine\nLearning and Python". Do not cross a
    # clause boundary on the current line.
    if left and clause == prefix:
        prev = text[text.rfind("\n", 0, left - 1) + 1:left - 1]
        if not re.search(r"[.!?;]\s*$", prev):
            cue = non_evidence(prev + " ")
            unfinished = re.search(r"\b(?:learning|studying|pursuing|exploring|with|in|of|to|used)\s*:?\s*$", prev, re.I)
            wrapped_learning = re.match(r"\s*learning\b", prefix, re.I)
            if (cue and (not prefix.strip() or unfinished)) or wrapped_learning:
                clause = prev + " " + clause
    return excerpt, clause


def extract_skills(sections):
    """Return (canonical skill names, {skill: [evidence, ...]}). No JD input."""
    found = {}
    for section in SKILL_SECTIONS:
        text = sections.get(section, "")
        matches = []
        for canonical, pattern in _patterns():
            matches.extend((m.start(), m.end(), canonical) for m in pattern.finditer(text))
        # Prefer longer overlapping aliases (MS Excel over Excel).
        used = []
        for start, end, canonical in sorted(matches, key=lambda m: (m[0], -(m[1] - m[0]), m[2])):
            if any(start < b and end > a for a, b in used):
                continue
            used.append((start, end))
            excerpt, clause = _context(text, start, end)
            tail = text[end:].split("\n", 1)[0]
            if non_evidence(clause) or re.match(r"\s*\(?\s*(?:currently\s+)?(?:learning|in progress|planned|not yet acquired)\b", tail, re.I):
                continue
            item = evidence(section, excerpt)
            bucket = found.setdefault(canonical, [])
            if item not in bucket:
                bucket.append(item)
    return list(found), found
