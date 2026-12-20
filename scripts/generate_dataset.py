"""Generate the synthetic CV / JD labelling dataset.

Usage (from project root):  python scripts/generate_dataset.py

Creates CVs C002-C020 (DOCX + PDF), edge-case files C021-C025, and rewrites
data/metadata/candidates.csv, cv_jd_labels.csv, cv_extraction_labels.json,
accepted_skill_forms.json.
C001 (hand-made DOCX) is kept as it is. Rows of manually added CVs (C026 and up)
are preserved. All people/companies are fictional.
"""
import csv
import json
import random
import re
from pathlib import Path

import pymupdf
from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
JD_DIR = ROOT / "data" / "job_descriptions"
CV_DIR = ROOT / "data" / "sample_cvs"
META = ROOT / "data" / "metadata"

# canonical skill -> (accepted surface forms, experience bullet template)
SKILLS = {
    "Python": (["Python"], "Built automation scripts and application features using {s}."),
    "Java": (["Java"], "Developed backend modules in {s}."),
    "SQL": (["SQL"], "Wrote {s} queries to retrieve and manage data."),
    "Git": (["Git", "GitHub"], "Used {s} for version control and code collaboration."),
    "REST APIs": (["REST APIs", "RESTful APIs"], "Designed and integrated {s} for internal systems."),
    "Object-Oriented Programming": (["Object-Oriented Programming", "OOP"], "Applied {s} principles to build reusable components."),
    "Microsoft Excel": (["Microsoft Excel", "MS Excel", "Excel"], "Built reports and pivot tables in {s}."),
    "Data Cleaning": (["Data Cleaning", "Data Cleansing"], "Performed {s} to resolve missing and inconsistent records."),
    "Data Analysis": (["Data Analysis", "Data Analytics"], "Carried out {s} to support business decisions."),
    "Power BI": (["Power BI"], "Created interactive dashboards in {s}."),
    "Pandas": (["Pandas"], "Processed and summarised datasets with {s}."),
    "Requirements Gathering": (["Requirements Gathering", "Requirements Elicitation"], "Led {s} workshops with business users."),
    "Business Process Modelling": (["Business Process Modelling", "Business Process Modeling"], "Produced {s} diagrams for current and future state processes."),
    "Stakeholder Management": (["Stakeholder Management", "Stakeholder Engagement"], "Practised {s} across finance and operations teams."),
    "Business Analysis": (["Business Analysis"], "Performed {s} for system improvement projects."),
    "Machine Learning": (["Machine Learning", "ML"], "Trained and evaluated {s} models for prediction tasks."),
    "Statistical Analysis": (["Statistical Analysis", "Statistical Modelling"], "Applied {s} to validate results."),
    "Data Preprocessing": (["Data Preprocessing", "Data Pre-processing"], "Completed {s} including encoding and scaling."),
    "Recruitment Coordination": (["Recruitment Coordination", "Recruitment Support"], "Handled {s} including interview scheduling."),
    "Communication": (["Communication", "Communication Skills"], "Demonstrated strong {s} when liaising with candidates and managers."),
    "HR Administration": (["HR Administration", "HR Administrative Support"], "Provided {s} for a team of 40 employees."),
    "Employee Records Management": (["Employee Records Management", "Employee Records Maintenance"], "Maintained accurate employee files through {s}."),
    "Microsoft Word": (["Microsoft Word", "MS Word"], "Prepared offer letters and policy documents in {s}."),
}

ROLE = {
    "JD001": dict(exp_title="Junior Software Engineer", degree="Bachelor of Science in Information Technology",
                  extras=["Docker", "AWS", "Agile Development"]),
    "JD002": dict(exp_title="Data Analyst", degree="Bachelor of Science in Statistics",
                  extras=["Pandas", "Tableau", "Data Visualisation"]),
    "JD003": dict(exp_title="Business Analyst", degree="Bachelor of Business Administration",
                  extras=["Power BI", "Jira", "UML"]),
    "JD004": dict(exp_title="Junior Data Scientist", degree="Bachelor of Science in Data Science",
                  extras=["Scikit-learn", "TensorFlow", "Data Visualisation"]),
    "JD005": dict(exp_title="HR Assistant", degree="Diploma in Human Resource Management",
                  extras=["HRIS", "Onboarding", "Time Management"]),
}
NAMES = ["Nimali Fernando", "Kasun Silva", "Tharindu Jayasinghe", "Dilini Wickramasinghe", "Ruwan Bandara",
         "Sanduni Rathnayake", "Chamara Gunawardena", "Ishara Dissanayake", "Malith Herath", "Nadeesha Karunaratne",
         "Pasindu Senanayake", "Hasini Abeysekera", "Lakmal Weerasinghe", "Thilini Samarasinghe", "Supun Amarasinghe",
         "Anjali Mendis", "Dinesh Kumara", "Rashmi Ekanayake", "Buddhika Liyanage"]
COMPANIES = ["Lanka Digital Solutions", "Island Data Systems", "Ceylon Insight Partners", "Serendib Tech Labs", "Blue Lagoon Consulting"]
CITIES = ["Colombo", "Kandy", "Galle", "Negombo", "Kurunegala"]
SCENARIOS = ["strong", "partial", "weak", "tricky"]
FORMATS = {"strong": "docx", "partial": "pdf", "weak": "docx", "tricky": "pdf"}
CROSS_PAIRS = [("C001", "JD002"), ("C001", "JD004"), ("C002", "JD002"), ("C005", "JD004"), ("C005", "JD003"),
               ("C006", "JD004"), ("C009", "JD002"), ("C009", "JD005"), ("C013", "JD002"), ("C013", "JD001"),
               ("C017", "JD003"), ("C017", "JD002")]


def load_jds():
    jds = {}
    for f in sorted(JD_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        jds[d["job_id"]] = d
    return jds


def form(skill, alt=False):
    forms = SKILLS[skill][0]
    return forms[1] if alt and len(forms) > 1 else forms[0]


def make_profile(idx, jd_id, scenario, jd):
    req, role = jd["required_skills"], ROLE[jd_id]
    if scenario == "strong":
        claimed, trap, n_extra = list(req), None, 3
    elif scenario == "partial":
        claimed, trap, n_extra = req[::2], None, 2
    elif scenario == "weak":
        claimed, trap, n_extra = req[-1:], None, 0
    else:  # tricky: alt wording + one skill only "currently learning"
        trap = req[3]
        claimed, n_extra = [s for s in req if s != trap], 1
    return dict(idx=idx, jd_id=jd_id, scenario=scenario, claimed=claimed, trap=trap,
                extras=role["extras"][:n_extra], name=NAMES[idx - 2], jd=jd)


def build_content(p):
    """Return (header_lines, sections). sections = [(heading, [item,...])]; item kinds: p, b, kv."""
    jd, role, sc, i = p["jd"], ROLE[p["jd_id"]], p["scenario"], p["idx"]
    alt = sc == "tricky"
    first, last = p["name"].split(" ", 1)[0], p["name"].split(" ", 1)[1]
    header = [p["name"].upper(), jd["job_title"],
              f"Email: {first.lower()}.{last.lower()}@example.com",
              f"Phone: +94 77 000 00{i:02d}", f"Location: {CITIES[i % 5]}, Sri Lanka"]
    years = 0 if sc in ("weak",) else max(jd["minimum_experience_years"] + (1 if sc in ("strong", "tricky") else 0), 1)
    sf = [form(s, alt) for s in p["claimed"]]
    top3 = ", ".join(sf[:3]) if len(sf) < 3 else f"{sf[0]}, {sf[1]} and {sf[2]}"
    if years:
        summary = [("p", f"{jd['job_title']} with {years} year{'s' if years > 1 else ''} of experience. Skilled in {top3}.")]
    else:
        summary = [("p", f"Recent graduate seeking an entry-level {jd['job_title']} role. Familiar with {top3}.")]
    if p["trap"]:
        summary.append(("p", f"Currently learning {form(p['trap'])}."))
    H = (dict(summary="PROFILE", skills="CORE COMPETENCIES", exp="EMPLOYMENT HISTORY", edu="ACADEMIC BACKGROUND", cert="CERTIFICATES")
         if alt else dict(summary="PROFESSIONAL SUMMARY", skills="TECHNICAL SKILLS", exp="WORK EXPERIENCE", edu="EDUCATION", cert="CERTIFICATIONS"))
    secs = [(H["summary"], summary)]
    skill_items = []
    if alt:
        skill_items.append(("p", " | ".join(sf + p["extras"])))
    else:
        for n, chunk in enumerate([sf[k:k + 3] for k in range(0, len(sf), 3)]):
            skill_items.append(("kv", ["Core Skills", "Tools & Methods", "Other Skills"][n % 3], ", ".join(chunk)))
        if p["extras"]:
            skill_items.append(("kv", "Additional Skills", ", ".join(p["extras"])))
    secs.append((H["skills"], skill_items))
    if years:
        end_year = 2025
        bullets = [("b", SKILLS[s][1].format(s=form(s, alt))) for s in p["claimed"][: 4 if sc != "partial" else 2]]
        secs.append((H["exp"], [("p", role["exp_title"]), ("p", f"{COMPANIES[i % 5]} (Fictional Company)"),
                                ("p", f"January {end_year + 1 - years} \u2013 December {end_year}")] + bullets))
    start = 2020 if sc != "weak" else 2021
    secs.append((H["edu"], [("p", role["degree"]), ("p", f"Sample Institute of Technology (Fictional Institution)"),
                            ("p", f"{start} \u2013 {start + 3}")]))
    if sc in ("strong", "tricky") and jd["preferred_certifications"]:
        secs.append((H["cert"], [("p", f"{jd['preferred_certifications'][0]} (Synthetic Sample Credential)")]))
    if sc in ("weak", "partial"):
        s = p["claimed"][-1]
        secs.append(("PROJECTS", [("p", "Final Year Project"),
                                  ("b", f"Built a small prototype and documented the work, using {form(s)}.")]))
    return header, secs


def facts_from(p, secs):
    """Ground truth for information extraction, read from the structure of a generated CV."""
    by = dict(secs)
    first = lambda *names: next((by[n] for n in names if n in by), [])
    edu, exp, cert = first("EDUCATION", "ACADEMIC BACKGROUND"), first("WORK EXPERIENCE", "EMPLOYMENT HISTORY"), first("CERTIFICATIONS", "CERTIFICATES")
    years = (2026 - int(re.search(r"(\d{4})", exp[2][1]).group(1))) if exp else 0
    return {
        "job_role": p["jd"]["job_title"],
        "skills": list(p["claimed"]) + list(p["extras"]),
        "education": [{"degree": edu[0][1], "institution": edu[1][1]}],
        "certifications": [c[1].replace(" (Synthetic Sample Credential)", "") for c in cert],
        "experience": [{"job_title": exp[0][1], "company": exp[1][1], "years": years}] if exp else [],
        "total_experience_years": years,
    }


# C001 is hand-made, so its extraction ground truth is written by hand
C001_FACTS = {
    "job_role": "Software Engineer",
    "skills": ["Python", "Java", "SQL", "MySQL", "Git", "GitHub", "REST APIs", "Object-Oriented Programming", "Docker", "Unit Testing"],
    "education": [{"degree": "Bachelor of Science in Information Technology", "institution": "Sample Institute of Technology (Fictional Institution)"}],
    "certifications": ["AWS Certified Cloud Practitioner"],
    "experience": [{"job_title": "Junior Software Engineer", "company": "Lanka Digital Solutions (Fictional Company)", "years": 2}],
    "total_experience_years": 2,
}


def plain_text(header, secs):
    out = list(header)
    for h, items in secs:
        out.append(h)
        for it in items:
            out.append(" ".join(it[1:]))
    return "\n".join(out)


def mentioned(text, skill):
    """Skills explicitly present in text (ignoring 'Currently learning ...' lines)."""
    text = "\n".join(l for l in text.split("\n") if not l.startswith("Currently learning"))
    return any(re.search(r"(?<![A-Za-z])" + re.escape(f) + r"(?![A-Za-z])", text, re.I) for f in SKILLS[skill][0])


def write_docx(path, header, secs, table_skills=False):
    d = Document()
    r = d.add_paragraph().add_run(header[0])
    r.bold, r.font.size = True, Pt(16)
    for h in header[1:]:
        d.add_paragraph(h)
    for heading, items in secs:
        d.add_paragraph().add_run(heading).bold = True
        kvs = [it for it in items if it[0] == "kv"]
        if table_skills and kvs:
            t = d.add_table(rows=0, cols=2)
            for _, a, b in kvs:
                row = t.add_row().cells
                row[0].text, row[1].text = a, b
        for it in items:
            if it[0] == "p":
                d.add_paragraph(it[1])
            elif it[0] == "b":
                d.add_paragraph(it[1], style="List Bullet")
            elif it[0] == "kv" and not table_skills:
                d.add_paragraph(f"{it[1]}: {it[2]}")
    d.save(str(path))


def write_pdf(path, header, secs):
    doc = pymupdf.open()
    state = {"page": None, "y": 0}

    def new_page():
        state["page"], state["y"] = doc.new_page(), 60

    def line(text, size=10.5, font="helv", gap=4):
        text = text.replace("\u2013", "-")  # base-14 PDF fonts cannot draw an en dash reliably
        words, cur, lines = text.split(" "), "", []
        for w in words:
            t = (cur + " " + w).strip()
            if cur and pymupdf.get_text_length(t, fontname=font, fontsize=size) > 495:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
        for l in lines:
            if state["y"] > 790:
                new_page()
            state["page"].insert_text((50, state["y"]), l, fontname=font, fontsize=size)
            state["y"] += size + gap

    new_page()
    line(header[0], 16, "hebo", 6)
    for h in header[1:]:
        line(h)
    for heading, items in secs:
        state["y"] += 8
        line(heading, 12, "hebo", 5)
        for it in items:
            line({"p": "", "b": "\u2022 ", "kv": ""}[it[0]] + (it[1] if it[0] != "kv" else f"{it[1]}: {it[2]}"))
    doc.save(str(path))
    doc.close()


def pdf_bytes_to_scanned(src_pdf, dst_pdf):
    """Render a text PDF to an image and save an image-only PDF (simulates a scan)."""
    src = pymupdf.open(str(src_pdf))
    pix = src[0].get_pixmap(dpi=100)
    out = pymupdf.open()
    out.new_page(width=src[0].rect.width, height=src[0].rect.height).insert_image(src[0].rect, pixmap=pix)
    out.save(str(dst_pdf))
    out.close()
    src.close()


def main():
    jds = load_jds()
    (CV_DIR / "docx").mkdir(parents=True, exist_ok=True)
    (CV_DIR / "pdf").mkdir(parents=True, exist_ok=True)
    (CV_DIR / "edge_cases").mkdir(parents=True, exist_ok=True)
    cands, profiles, truth = [], {}, {"C001": C001_FACTS}
    # C001 is hand-made; register its ground truth (all six SE required skills stated)
    profiles["C001"] = dict(claimed=list(jds["JD001"]["required_skills"]), extras=["Docker", "Unit Testing"], trap=None, scenario="strong")
    cands.append(["C001", "Software Engineer", "C001_Software_Engineer.docx", "docx", "synthetic", "strong", "success"])
    idx = 2
    for jd_id in sorted(jds):
        jd = jds[jd_id]
        for sc in (SCENARIOS if jd_id != "JD001" else SCENARIOS[1:]):
            p = make_profile(idx, jd_id, sc, jd)
            header, secs = build_content(p)
            text = plain_text(header, secs)
            stated = {s for s in SKILLS if mentioned(text, s)}
            expected = set(p["claimed"]) | {e for e in p["extras"] if e in SKILLS}
            assert stated == expected, (idx, sc, stated ^ expected)  # self-check of ground truth
            fmt = FORMATS[sc]
            fname = f"C{idx:03d}_{jd['job_title'].replace(' ', '_')}.{fmt}"
            if fmt == "docx":
                write_docx(CV_DIR / "docx" / fname, header, secs, table_skills=(sc == "weak"))
            else:
                write_pdf(CV_DIR / "pdf" / fname, header, secs)
            cid = f"C{idx:03d}"
            profiles[cid] = p
            truth[cid] = facts_from(p, secs)
            cands.append([cid, jd["job_title"], fname, fmt, "synthetic", sc, "success"])
            idx += 1
    # numbering must end at C020 (C001 is the hand-made CV)
    assert idx == 21, idx
    # ---- edge cases (not labelled; used for parser robustness tests) ----
    p = make_profile(2, "JD001", "strong", jds["JD001"])
    header, secs = build_content(p)
    tmp = CV_DIR / "edge_cases" / "_tmp.pdf"
    write_pdf(tmp, header, secs)
    pdf_bytes_to_scanned(tmp, CV_DIR / "edge_cases" / "C021_Scanned_Image_CV.pdf")
    tmp.unlink()
    rnd = random.Random(7)
    (CV_DIR / "edge_cases" / "C022_Corrupted_CV.pdf").write_bytes(bytes(rnd.randrange(256) for _ in range(2048)))
    (CV_DIR / "edge_cases" / "C023_Empty_CV.docx").write_bytes(b"")
    (CV_DIR / "edge_cases" / "C024_Unsupported_CV.txt").write_text(plain_text(header, secs), encoding="utf-8")
    write_pdf(CV_DIR / "edge_cases" / "_plain.pdf", header, secs)
    doc = pymupdf.open(str(CV_DIR / "edge_cases" / "_plain.pdf"))
    doc.save(str(CV_DIR / "edge_cases" / "C025_Password_Protected_CV.pdf"), encryption=pymupdf.PDF_ENCRYPT_AES_256,
             user_pw="secret", owner_pw="secret")
    doc.close()
    (CV_DIR / "edge_cases" / "_plain.pdf").unlink()
    for cid, name, fmt, status in [("C021", "C021_Scanned_Image_CV.pdf", "pdf", "empty"),
                                   ("C022", "C022_Corrupted_CV.pdf", "pdf", "failed"),
                                   ("C023", "C023_Empty_CV.docx", "docx", "failed"),
                                   ("C024", "C024_Unsupported_CV.txt", "txt", "failed"),
                                   ("C025", "C025_Password_Protected_CV.pdf", "pdf", "failed")]:
        cands.append([cid, "Software Engineer", name, fmt, "synthetic_edge_case", "edge_case", status])
    # ---- labels ----
    pairs = [(cid, pr["jd_id"]) for cid, pr in profiles.items() if cid != "C001"] + [("C001", "JD001")] + CROSS_PAIRS
    pairs = sorted(set(pairs))
    rows = []
    for cid, jd_id in pairs:
        pr = profiles[cid]
        stated = set(pr["claimed"]) | set(pr["extras"])
        req = jds[jd_id]["required_skills"]
        ev = [s for s in req if s in stated]
        nev = [s for s in req if s not in stated]
        note = f"{len(ev)} of {len(req)} required skills explicitly stated ({pr['scenario']} CV" + \
               (", cross-role pair)" if jds_for(cid, profiles) != jd_id else ")")
        if pr.get("trap") and pr["trap"] in req and pr["trap"] in nev:
            note += f"; '{pr['trap']}' appears only as 'currently learning', so it is not counted as evidenced"
        rows.append([cid, jd_id, "|".join(ev), "|".join(nev), note])
    # keep rows of manually added CVs (any candidate_id this script does not create)
    generated = {c[0] for c in cands}
    cands += [r for r in read_rows("candidates.csv") if r[0] not in generated]
    rows += [r for r in read_rows("cv_jd_labels.csv") if r[0] not in generated]
    truth.update({k: v for k, v in read_json("cv_extraction_labels.json").items() if k not in generated})
    with open(META / "cv_jd_labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["candidate_id", "job_id", "evidenced_required_skills", "not_evidenced_required_skills", "evidence_notes"])
        w.writerows(rows)
    with open(META / "candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["candidate_id", "job_role", "cv_file_name", "file_format", "dataset_type", "scenario", "expected_parse_status"])
        w.writerows(cands)
    (META / "cv_extraction_labels.json").write_text(
        json.dumps(dict(sorted(truth.items())), indent=2, ensure_ascii=False), encoding="utf-8")
    (META / "accepted_skill_forms.json").write_text(
        json.dumps({k: v[0] for k, v in SKILLS.items()}, indent=2), encoding="utf-8")
    print(f"CVs: {len(cands)} files | labelled CV-JD pairs: {len(rows)}")


def read_rows(name):
    """Existing CSV rows without the header (used to keep manually added CVs)."""
    path = META / name
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return [r for r in list(csv.reader(f))[1:] if r]


def read_json(name):
    path = META / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def jds_for(cid, profiles):
    return "JD001" if cid == "C001" else profiles[cid]["jd_id"]


if __name__ == "__main__":
    main()