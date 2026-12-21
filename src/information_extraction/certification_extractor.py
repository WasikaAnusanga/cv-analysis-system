"""Extract explicitly listed credentials; do not verify their validity."""
import re
from .common import evidence, lines, non_evidence, value


def extract_certifications(text):
    names, sources = [], {}
    for line in lines(text):
        for part in value(line).split("|"):
            name = re.sub(r"\s*\(Synthetic Sample Credential\)\s*$", "", part, flags=re.I).strip()
            if not name or non_evidence(name) or re.search(r"\b(?:in progress|planned|pending|not yet obtained)\b", name, re.I):
                continue
            if re.fullmatch(r"(?:none|n/?a|nil|no certifications?(?: yet)?|not applicable)[.!]?", name, re.I):
                continue
            if not re.search(r"[A-Za-z]", name):
                continue
            key = next((x for x in names if x.casefold() == name.casefold()), name)
            if key not in sources:
                names.append(key)
                sources[key] = []
            item = evidence("certifications", line)
            if item not in sources[key]:
                sources[key].append(item)
    return names, sources
