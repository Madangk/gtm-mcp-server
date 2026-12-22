"""Run with:  python -m unittest discover tests"""
import unittest

from gtm_mcp.jobboards import normalise
from gtm_mcp.meddpicc import scorecard
from gtm_mcp.roi import modernisation_roi
from gtm_mcp.signals import match_title, score_titles
from gtm_mcp.usage import commit_recommendation


class TestSignals(unittest.TestCase):
    def test_leadership_beats_platform(self):
        self.assertEqual(match_title("Head of Data Engineering")["signal"], "Data leadership hire")

    def test_seniority_boost(self):
        self.assertEqual(match_title("Senior Data Engineer")["score"], 4.5)

    def test_whole_words(self):
        self.assertIsNone(match_title("Netlify Support Specialist"))

    def test_account_status(self):
        r = score_titles(["Head of Data", "Senior Data Engineer", "Senior Data Engineer", "Recruiter"])
        self.assertEqual(r["status"], "Hot")  # 7.5 + 4.5 + 4.5
        self.assertEqual(r["relevant_roles"], 3)
        self.assertIn("Head of Data", r["talking_point"])


class TestMeddpicc(unittest.TestCase):
    def test_strong_deal_can_commit(self):
        r = scorecard({k: 3 for k in ["metrics", "economic_buyer", "decision_criteria", "decision_process",
                                      "paper_process", "identify_pain", "champion", "competition"]})
        self.assertEqual((r["total"], r["status"], r["can_forecast_commit"]), (24, "Strong", True))

    def test_no_champion_blocks_commit(self):
        r = scorecard({"metrics": 3, "economic_buyer": 3, "decision_criteria": 3, "decision_process": 3,
                       "paper_process": 3, "identify_pain": 3, "champion": 0, "competition": 3})
        self.assertFalse(r["can_forecast_commit"])
        self.assertEqual(r["commit_blockers"], ["Champion"])
        self.assertEqual(r["top_gaps"][0]["element"], "Champion")

    def test_rejects_bad_scores(self):
        with self.assertRaises(ValueError):
            scorecard({"metrics": 4})
        with self.assertRaises(ValueError):
            scorecard({"budget": 2})


class TestRoi(unittest.TestCase):
    def test_matches_hand_calculation(self):
        r = modernisation_roi(10000, 0, 2, 0.5, 100000, 10, 1, 50, -0.2, 0.5, 0.5, 60000)
        self.assertEqual(r["years"][0]["current_cost"], 244000)
        self.assertEqual(r["years"][1]["new_cost"], 158000)
        self.assertEqual(r["net_savings"], 198000)
        self.assertAlmostEqual(r["roi"], 3.3, places=3)


class TestUsage(unittest.TestCase):
    def test_ready_to_commit(self):
        r = commit_recommendation([10000 * 1.03 ** i for i in range(12)])
        self.assertEqual(r["status"], "Ready to commit")
        self.assertLessEqual(r["recommended_commit"], r["run_rate_annual"] * 1.15)

    def test_churn(self):
        self.assertEqual(commit_recommendation([20000 * 0.94 ** i for i in range(12)])["status"], "Churn risk")

    def test_committed_expand(self):
        r = commit_recommendation([8000] * 12, plan="committed", annual_commit=60000)
        self.assertEqual(r["status"], "Expand")

    def test_too_early(self):
        self.assertEqual(commit_recommendation([0, 0, 5000, 6000])["status"], "Too early")


class TestJobBoards(unittest.TestCase):
    def test_normalise_each_board(self):
        gh = {"jobs": [{"title": "Data Engineer", "location": {"name": "Bengaluru"}, "absolute_url": "u",
                        "first_published": "2026-12-01T10:00:00Z", "departments": [{"name": "Data"}]}]}
        lv = [{"text": "SRE", "categories": {"team": "Infra", "location": "Remote"}, "hostedUrl": "u", "createdAt": 1764547200000}]
        ab = {"jobs": [{"title": "ML Engineer", "department": "AI", "location": "Pune", "jobUrl": "u",
                        "publishedAt": "2026-12-02T00:00:00Z", "isListed": True},
                       {"title": "Hidden", "isListed": False}]}
        self.assertEqual(normalise("greenhouse", gh)[0]["posted"], "2026-12-01")
        self.assertEqual(normalise("lever", lv)[0]["department"], "Infra")
        self.assertEqual([j["title"] for j in normalise("ashby", ab)], ["ML Engineer"])


if __name__ == "__main__":
    unittest.main()
