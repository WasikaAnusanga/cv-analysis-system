
import unittest

from src.explainability import (
    get_skill_evidence,
    attach_evidence,
    build_explainability_report
)


class TestExplainability(unittest.TestCase):

    def setUp(self):

        self.extracted_cv = {
            "status": "success",

            "skill_evidence": {
                "Python": [
                    {
                        "section": "Technical Skills",
                        "text": "Experienced in Python programming"
                    }
                ],

                "SQL": [
                    {
                        "section": "Projects",
                        "text": "Used SQL for database management"
                    }
                ]
            }
        }

        self.matching_result = {
            "candidate_id": "C001",
            "job_id": "JD001",
            "job_title": "Data Analyst",

            "cv_status": "success",

            "evidenced_required_skills": [
                "Python",
                "SQL"
            ],

            "not_evidenced_required_skills": [
                "Java"
            ],

            "evidenced_preferred_skills": [],

            "not_evidenced_preferred_skills": [
                "Power BI"
            ],

            "coverage": {
                "required_skill_coverage": 0.6667,
                "preferred_skill_coverage": 0.0
            },

            "reference_context": {},

            "warnings": []
        }

    def test_get_skill_evidence(self):

        result = get_skill_evidence(
            "Python",
            self.extracted_cv["skill_evidence"]
        )

        self.assertEqual(len(result), 1)

        self.assertEqual(
            result[0]["section"],
            "Technical Skills"
        )

    def test_case_insensitive_matching(self):

        result = get_skill_evidence(
            "python",
            self.extracted_cv["skill_evidence"]
        )

        self.assertEqual(len(result), 1)

    def test_missing_evidence(self):

        result = get_skill_evidence(
            "Java",
            self.extracted_cv["skill_evidence"]
        )

        self.assertEqual(result, [])

    def test_attach_evidence(self):

        result = attach_evidence(
            ["Python", "Java"],
            self.extracted_cv["skill_evidence"]
        )

        self.assertEqual(
            result[0]["evidence_status"],
            "evidenced"
        )

        self.assertEqual(
            result[1]["evidence_status"],
            "evidence_missing"
        )

    def test_build_explainability_report(self):

        report = build_explainability_report(
            self.matching_result,
            self.extracted_cv
        )

        self.assertEqual(
            report["decision_mode"],
            "decision_support_only"
        )

        self.assertEqual(
            report["required_skills"]["not_evidenced"][0]["skill"],
            "Java"
        )

        self.assertEqual(
            report["required_skills"]["evidenced"][0]["skill"],
            "Python"
        )

    def test_na_coverage(self):

        matching = self.matching_result.copy()

        matching["coverage"] = {
            "required_skill_coverage": "N/A",
            "preferred_skill_coverage": "N/A"
        }

        report = build_explainability_report(
            matching,
            self.extracted_cv
        )

        self.assertIn(
            "No confirmed required skills",
            report["summary"]
        )

    def test_non_success_cv(self):

        matching = self.matching_result.copy()
        matching["cv_status"] = "failed"

        report = build_explainability_report(
            matching,
            self.extracted_cv
        )

        self.assertIn(
            "failed",
            report["summary"]
        )

    def test_no_skill_evidence(self):

        extracted = {
            "status": "success",
            "skill_evidence": {}
        }

        report = build_explainability_report(
            self.matching_result,
            extracted
        )

        self.assertEqual(
            report["required_skills"]["evidenced"][0][
                "evidence_status"
            ],
            "evidence_missing"
        )


if __name__ == "__main__":
    unittest.main()
