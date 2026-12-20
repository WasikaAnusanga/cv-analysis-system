import json
from pathlib import Path

import jsonschema
import pymupdf
import pytest
from docx import Document

from src.cv_parser import parse_bytes, parse_cv, parse_files, parse_folder
from src.cv_parser.text_preprocessing import clean_text, split_sections

SCHEMA = json.loads((Path(__file__).parents[1] / "docs/schemas/parsed_cv.schema.json").read_text())
CV_TEXT = ("ALEX PERERA\nSKILLS\nPython, SQL, Git\nEXPERIENCE\nJunior Software Engineer at a fictional company "
           "developing REST APIs.\nEDUCATION\nBSc in IT")


def make_pdf(path, text):
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text, fontsize=11)
    doc.save(str(path))
    doc.close()


def make_docx(path, text):
    d = Document()
    for line in text.split("\n"):
        d.add_paragraph(line)
    d.save(str(path))


def check_schema(r):
    jsonschema.validate(r, SCHEMA)


def test_docx_success(tmp_path):
    f = tmp_path / "C010_Test.docx"
    make_docx(f, CV_TEXT)
    r = parse_cv(f)
    check_schema(r)
    assert r["status"] == "success" and r["candidate_id"] == "C010"
    assert "Python" in r["sections"]["skills"]


def test_pdf_success(tmp_path):
    f = tmp_path / "C011_Test.pdf"
    make_pdf(f, CV_TEXT)
    r = parse_cv(f)
    check_schema(r)
    assert r["status"] == "success" and r["page_count"] == 1
    assert "skills" in r["sections"] and "education" in r["sections"]


def test_docx_table_text_is_extracted(tmp_path):
    f = tmp_path / "T.docx"
    d = Document()
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Python", "Expert"
    d.save(str(f))
    assert "Python | Expert" in parse_cv(f)["clean_text"]


def test_scanned_or_blank_pdf_is_empty(tmp_path):
    f = tmp_path / "scan.pdf"
    make_pdf(f, "")
    r = parse_cv(f)
    check_schema(r)
    assert r["status"] == "empty" and r["warnings"]


def test_unsupported_type(tmp_path):
    f = tmp_path / "cv.txt"
    f.write_text("hello")
    r = parse_cv(f)
    check_schema(r)
    assert r["status"] == "failed" and "Unsupported" in r["error"]


@pytest.mark.parametrize("name", ["bad.pdf", "bad.docx"])
def test_corrupted_file_does_not_crash(tmp_path, name):
    f = tmp_path / name
    f.write_bytes(b"this is not a real document")
    r = parse_cv(f)
    check_schema(r)
    assert r["status"] == "failed"


def test_zero_byte_and_missing_file(tmp_path):
    f = tmp_path / "zero.pdf"
    f.write_bytes(b"")
    assert parse_cv(f)["status"] == "failed"
    assert parse_cv(tmp_path / "nope.docx")["status"] == "failed"


def test_password_protected_pdf(tmp_path):
    f = tmp_path / "locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), CV_TEXT)
    doc.save(str(f), encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret", owner_pw="secret")
    doc.close()
    r = parse_cv(f)
    assert r["status"] == "failed" and "password" in r["error"].lower()


def test_clean_text_normalises():
    out = clean_text("• Built   APIs\u200b\n●  Used Git\n\n\n\nde-\nvelopment")
    assert out.startswith("- Built APIs\n- Used Git") and "development" in out


def test_split_sections_variants():
    s = split_sections("Name\nTechnical Skills:\nPython\nWORK EXPERIENCE\nDev\nCertificates\nAWS")
    assert set(s) == {"header", "skills", "experience", "certifications"}


def test_parse_folder_writes_json(tmp_path):
    src = tmp_path / "in"
    src.mkdir()
    make_docx(src / "C001_a.docx", CV_TEXT)
    (src / "x.txt").write_text("nope")
    res = parse_folder(src, tmp_path / "out")
    assert len(res) == 2 and (tmp_path / "out" / "C001_a.json").exists()


def test_parse_files_gives_unique_ids(tmp_path):
    for n in ["resume.docx", "John CV.docx", "C001_a.docx", "C001_b.docx"]:
        make_docx(tmp_path / n, CV_TEXT)
    res = parse_files([tmp_path / n for n in ["resume.docx", "John CV.docx", "C001_a.docx", "C001_b.docx"]])
    ids = [r["candidate_id"] for r in res]
    assert len(set(ids)) == 4 and ids[2] == "C001"


def test_single_unnamed_files_do_not_share_an_id(tmp_path):
    make_docx(tmp_path / "a.docx", CV_TEXT)
    make_docx(tmp_path / "b.docx", CV_TEXT)
    assert parse_cv(tmp_path / "a.docx")["candidate_id"] != parse_cv(tmp_path / "b.docx")["candidate_id"]


def test_parse_bytes_from_upload(tmp_path):
    f = tmp_path / "x.pdf"
    make_pdf(f, CV_TEXT)
    r = parse_bytes(f.read_bytes(), "My CV.pdf")
    check_schema(r)
    assert r["status"] == "success" and r["source_file"] == "My CV.pdf"
    bad = parse_bytes(b"not a pdf", "bad.pdf")
    assert bad["status"] == "failed"


def test_inline_skills_heading():
    s = split_sections("Name\nSkills: Python, SQL\nEXPERIENCE\nDev\nExperience: 3 years")
    assert s["skills"] == "Python, SQL" and "Experience: 3 years" in s["experience"]