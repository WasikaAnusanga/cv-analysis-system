"""Extract stated degrees and nearby institution/date lines from education."""
import re
from .common import evidence, lines, value

_DEGREE = re.compile(r"\b(?:bachelor(?:'s)?|master(?:'s)?|doctorate|doctor of|ph\.?d\.?|"
                     r"b\.?sc\.?|m\.?sc\.?|b\.?a\.?|m\.?a\.?|bba|mba|beng|meng|btech|"
                     r"diploma|associate degree|higher national diploma|hnd|gce|a[- ]level|o[- ]level)\b", re.I)
_INSTITUTION = re.compile(r"\b(?:university|institute|college|school|academy|polytechnic|institution)\b", re.I)
_DATE = re.compile(r"\b(?:19|20)\d{2}\b")


def extract_education(text):
    result = []
    current = None
    for line in lines(text):
        item = value(line)
        if _DEGREE.search(item):
            # Support a common table/inline form: Degree | Institution | Dates.
            parts = [p.strip() for p in item.split("|")]
            degree = parts[0]
            current = {"degree": degree, "institution": None, "dates": None,
                       "evidence": [evidence("education", line)]}
            result.append(current)
            for part in parts[1:]:
                if _DATE.search(part) and not _INSTITUTION.search(part):
                    current["dates"] = part
                elif part:
                    current["institution"] = part
        elif current and not current["institution"] and _INSTITUTION.search(item):
            current["institution"] = item
            current["evidence"].append(evidence("education", line))
        elif current and not current["dates"] and _DATE.search(item):
            current["dates"] = item
            current["evidence"].append(evidence("education", line))
    return result
