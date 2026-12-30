"""Create the unseen synthetic test CVs and their labels."""
import json
from pathlib import Path

import docx
import fitz

OUT = Path(__file__).parent / "test_cases"

# id: (CV lines, skills a human reader should accept)
CASES = {
    "U01": (["Technical Skills", "Python, SQL, Git, Docker"], ["Python", "SQL", "Git", "Docker"]),
    "U02": (["Profile", "I excel at teamwork and communicate clearly."], []),
    "U03": (["Profile", "I have no experience with Java or Tableau."], []),
    "U04": (["Skills", "Python", "Currently learning: Power BI"], ["Python"]),
    "U05": (["Skills", "MS Excel, PowerBI, Data Cleansing"], ["Microsoft Excel", "Power BI", "Data Cleaning"]),
    "U06": (["Projects", "Built a churn model using sklearn and pandas."], ["Scikit-learn", "Pandas"]),
    "U07": (["Profile", "I want to gain experience in Machine Learning.", "Skills: SQL"], ["SQL"]),
    "U08": (["WHAT I KNOW", "Requirements elicitation | Stakeholder engagement | UML"],
            ["Requirements Gathering", "Stakeholder Management", "UML"]),
    "U09": (["Experience", "Prepared payroll and onboarding files using MS Word."], ["Onboarding", "Microsoft Word"]),
    "U10": (["Interests", "Reading about Java coffee farming."], []),
}


def write_docx(path, lines):
    doc = docx.Document()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(path)


def write_pdf(path, lines):
    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((60, 60 + i * 20), line, fontsize=11)
    doc.save(path)


OUT.mkdir(parents=True, exist_ok=True)
labels = {}
for n, (cid, (body, skills)) in enumerate(CASES.items()):
    ext, writer = ("pdf", write_pdf) if n % 2 else ("docx", write_docx)
    writer(OUT / f"{cid}.{ext}", [f"Test Candidate {cid}", *body])
    labels[cid] = {"file": f"{cid}.{ext}", "skills": skills}

(OUT / "labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
print(f"Created {len(labels)} CVs in {OUT}")
