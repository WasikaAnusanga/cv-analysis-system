"""Skill extraction scores on the unseen CVs."""
from common import load_cases, report

# Compare extracted skills with the hand labels
rows = [(cid, expected, set(profile["skills"])) for cid, expected, profile in load_cases()]
report("extraction_unseen", rows)
