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
    r"(?:learning|studying|pursuing)\s+|(?:plan|planning|hope|want|wish|intend)\s+to\s+(?:learn|study|use|obtain|pursue)|"
    r"interested\s+in|no\s+(?:prior\s+)?(?:experience|knowledge|skills?|familiarity)\s+(?:with|in|of)|"
    r"not\s+(?:yet\s+)?(?:familiar|experienced|proficient|skilled)\s+(?:with|in)|"
    r"never\s+(?:used|worked\s+with)|without\s+(?:experience\s+(?:with|in)\s+)?|"
    r"not\s+certified\s+in)\b", re.I)


def non_evidence(text):
    return bool(_NON_EVIDENCE.search(text))
