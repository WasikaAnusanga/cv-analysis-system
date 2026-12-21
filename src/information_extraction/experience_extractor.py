"""Conservative experience extraction with month-level intervals and evidence."""
import re
from .common import evidence, lines, value

_MONTHS = "January February March April May June July August September October November December".split()
_MONTH_MAP = {alias.lower(): i for i, month in enumerate(_MONTHS, 1) for alias in (month, month[:3])}
_MONTH = "(?:" + "|".join(sorted(_MONTH_MAP, key=len, reverse=True)) + ")"
_YEAR = r"(?:19|20)\d{2}"
_DATE_RANGE = re.compile(rf"\b(?:(?P<m1>{_MONTH})\.?\s+)?(?P<y1>{_YEAR})\s*(?:[-–—]|\bto\b)\s*"
                         rf"(?:(?:(?P<m2>{_MONTH})\.?\s+)?(?P<y2>{_YEAR})|(?P<current>present|current|now))\b", re.I)
_DURATION = re.compile(r"\b(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?(?:work\s+|professional\s+)?experience\b", re.I)
_ROLE = re.compile(r"\b(?:engineer|analyst|developer|scientist|assistant|manager|intern|officer|"
                   r"consultant|specialist|coordinator|administrator|designer|accountant|teacher|"
                   r"lead|director|associate|executive|technician|researcher|supervisor|architect)\b", re.I)
_COMPANY = re.compile(r"\b(?:company|ltd|limited|inc|corp|corporation|llc|pvt|plc|solutions|partners|systems|labs|consulting)\b", re.I)
_DUTY = re.compile(r"^(?:developed|built|managed|led|supported|worked|used|wrote|designed|"
                   r"handled|provided|performed|trained|applied|completed|practised|maintained|"
                   r"demonstrated|participated|collaborated)\b", re.I)


def _interval(match):
    if not match or not match['m1'] or not match['m2'] or not match['y2']:
        return None  # Year-only / present dates lack a precise fixed duration.
    start = int(match['y1']) * 12 + _MONTH_MAP[match['m1'].lower()] - 1
    end = int(match['y2']) * 12 + _MONTH_MAP[match['m2'].lower()] - 1
    return (start, end) if end >= start else None


def _years(months):
    return round(months / 12, 2)


def extract_experience(text, summary=""):
    """Return (jobs, evidenced total years, evidence). Unknown duration is null.

    Date ranges are inclusive calendar months. Overlaps are counted once.
    No experience section and no stated duration -> 0 evidenced years, not a claim
    of zero real-world experience.
    """
    rows = lines(text)
    jobs, intervals = [], []
    current = None
    for line in rows:
        item = value(line)
        # Support 'Role | Company | dates' and 'Role at Company'.
        parts = [part.strip() for part in item.split("|")]
        head = parts[0]
        head_date = _DATE_RANGE.search(head)
        heading = head[:head_date.start()].rstrip(" ,(-–—") if head_date else head
        title_company = re.split(r"\s+at\s+", heading, maxsplit=1, flags=re.I)
        date = _DATE_RANGE.search(item)
        is_role = (bool(_ROLE.search(title_company[0])) and not _DUTY.search(head)
                   and not re.search(r"\b(?:company|ltd|limited|inc|corp|corporation|llc|pvt|plc)\b", title_company[0], re.I)
                   and not line.startswith("- ")
                   and len(head.split()) <= 12)
        if is_role:
            current = {"job_title": title_company[0], "company": title_company[1] if len(title_company) > 1 else None,
                       "dates": None, "years": None, "evidence": [evidence("experience", line)]}
            jobs.append(current)
            if len(parts) > 1 and not _DATE_RANGE.search(parts[1]):
                current["company"] = parts[1]
        elif current and not current["company"] and not date and not _DUTY.search(item) and not line.startswith("- ") and len(item.split()) <= 12:
            if _COMPANY.search(item) or len(current["evidence"]) == 1:
                current["company"] = item
                current["evidence"].append(evidence("experience", line))
        if date and current and current["dates"] is None:
            current["dates"] = date.group(0)
            period = _interval(date)
            if period:
                intervals.append(period)
                current["years"] = _years(period[1] - period[0] + 1)
            ev = evidence("experience", line)
            if ev not in current["evidence"]:
                current["evidence"].append(ev)
    if jobs and len(intervals) == len(jobs):
        months = set()
        for start, end in intervals:
            months.update(range(start, end + 1))
        return jobs, _years(len(months)), [ev for job in jobs for ev in job["evidence"] if _DATE_RANGE.search(ev["text"])]
    for section, body in (("summary", summary), ("experience", text)):
        for line in lines(body):
            match = _DURATION.search(line)
            if match and not re.search(r"\b(?:no|not|less than|up to|required|seeking)\b", line[:match.start()], re.I):
                return jobs, float(match.group(1)), [evidence(section, line)]
    if jobs or text.strip():
        if re.fullmatch(r"\s*(?:none|n/?a|no(?: prior| work| professional)* experience)[.!]?\s*", text, re.I):
            return jobs, 0, [evidence("experience", text)]
        return jobs, None, []
    return jobs, 0, []
