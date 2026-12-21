"""Shared helpers. Evidence strings remain verbatim from parser-cleaned sections."""
import re


def evidence(section, text):
    return {"section": section, "text": text}


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def value(line):
    return re.sub(r"^[-•*]\s+", "", line).strip()


# The scope is deliberately conservative, not a general negation parser.
_NON_EVIDENCE = re.compile(
    r"\b(?:currently\s+(?:learning|studying|exploring|pursuing)|"
    r"(?:studying|pursuing)(?=\s)|(?:plan|planning|hope|want|wish|intend)\s+to\s+(?:learn|study|use|obtain|pursue)|"
    r"interested\s+in|no\s+(?:prior\s+)?(?:experience|knowledge|skills?|familiarity)\s+(?:with|in|of)|"
    r"not\s+(?:yet\s+)?(?:familiar|experienced|proficient|skilled)\s+(?:with|in)|"
    r"never\s+(?:used|worked\s+with)|"
    r"without\s+(?:any\s+)?(?:prior\s+)?(?:experience|knowledge|skills?|proficiency|exposure|familiarity)\s+(?:with|in|of|to)|"
    r"not\s+certified\s+in)\b", re.I)

# Bare 'learning' is a cue only when it is not part of a compound term.
_BARE_LEARNING = re.compile(r"\blearning\b(?=\s)", re.I)
_LEARNING_COMPOUND_PREFIX = re.compile(
    r"\b(?:(?:machine|deep|reinforcement|transfer|supervised|unsupervised|statistical)(?:\s+|[-–—]\s*)|e[-–—]\s*)$", re.I)


def non_evidence(text):
    if _NON_EVIDENCE.search(text):
        return True
    return any(not _LEARNING_COMPOUND_PREFIX.search(text[:match.start()])
               for match in _BARE_LEARNING.finditer(text))
