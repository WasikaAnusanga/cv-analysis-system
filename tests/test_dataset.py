"""Checks that the dataset files, labels and parser work together."""
import csv
import json
import re
from pathlib import Path

import pytest

from src.cv_parser import parse_cv

ROOT = Path(__file__).parents[1]
META = ROOT / "data" / "metadata"


def read_csv(name):
    with open(META / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


CANDS = read_csv("candidates.csv")
LABELS = read_csv("cv_jd_labels.csv")
JOBS = {r["job_id"] for r in read_csv("jobs.csv")}
FORMS = json.loads((META / "accepted_skill_forms.json").read_text(encoding="utf-8"))
EXTRACTION = json.loads((META / "cv_extraction_labels.json").read_text(encoding="utf-8"))
FILES = {p.name: p for p in (ROOT / "data" / "sample_cvs").rglob("*") if p.is_file() and p.name != ".gitkeep"}
PARSED = {}


def parsed(cid):
    if cid not in PARSED:
        row = next(r for r in CANDS if r["candidate_id"] == cid)
        PARSED[cid] = parse_cv(FILES[row["cv_file_name"]])
    return PARSED[cid]


def skill_in_text(skill, text):
    text = "\n".join(l for l in text.split("\n") if not l.startswith("Currently learning"))
    text = re.sub(r"\s+", " ", text)  # PDF line wraps can split a skill over two lines
    return any(re.search(r"(?<![A-Za-z])" + re.escape(f) + r"(?![A-Za-z])", text, re.I) for f in FORMS.get(skill, [skill]))


def test_at_least_30_labelled_pairs():
    assert len(LABELS) >= 30


def test_label_ids_are_valid():
    cids = {r["candidate_id"] for r in CANDS}
    assert all(r["candidate_id"] in cids and r["job_id"] in JOBS for r in LABELS)


def test_every_cv_file_exists():
    assert all(r["cv_file_name"] in FILES for r in CANDS)


@pytest.mark.parametrize("row", CANDS, ids=[r["candidate_id"] for r in CANDS])
def test_expected_parse_status(row):
    r = parsed(row["candidate_id"])
    assert r["status"] == row["expected_parse_status"], r["error"]
    assert r["candidate_id"] == row["candidate_id"]


@pytest.mark.parametrize("row", LABELS, ids=[f"{r['candidate_id']}-{r['job_id']}" for r in LABELS])
def test_labels_match_parsed_text(row):
    text = parsed(row["candidate_id"])["clean_text"]
    for s in filter(None, row["evidenced_required_skills"].split("|")):
        assert skill_in_text(s, text), f"{s} should be evidenced"
    for s in filter(None, row["not_evidenced_required_skills"].split("|")):
        assert not skill_in_text(s, text), f"{s} should NOT be evidenced"


def test_extraction_labels_cover_all_parsable_cvs():
    ok_ids = {r["candidate_id"] for r in CANDS if r["expected_parse_status"] == "success" and r["scenario"] != "manual"}
    assert ok_ids <= set(EXTRACTION)


@pytest.mark.parametrize("cid", sorted(EXTRACTION))
def test_extraction_labels_match_parsed_text(cid):
    text = re.sub(r"\s+", " ", parsed(cid)["clean_text"])
    truth = EXTRACTION[cid]
    for s in truth["skills"]:
        assert skill_in_text(s, text), f"skill {s}"
    for e in truth["education"]:
        assert e["degree"] in text and e["institution"] in text
    for c in truth["certifications"]:
        assert c in text
    for x in truth["experience"]:
        assert x["job_title"] in text and x["company"] in text