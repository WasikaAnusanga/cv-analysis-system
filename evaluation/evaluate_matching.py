"""JD matching scores: every unseen CV against every sample JD."""
from common import load_cases, report
from app.adapter import analyze_candidate, load_sample_jds

rows = []
jds = load_sample_jds()
for cid, skills, profile in load_cases():
    for jd in jds:
        required = jd["required_skills"]
        result = analyze_candidate(profile, jd, required, jd.get("preferred_skills", []))
        # Expected matches are the labelled skills that the JD requires
        expected = skills & set(required)
        found = set(result["matching"]["evidenced_required_skills"])
        rows.append((f"{cid}-{jd['job_id']}", expected, found))
report("matching_unseen", rows)
