import os
from io import BytesIO
import unittest
from unittest.mock import patch

from fastapi import HTTPException, UploadFile
import requests

from app.services import github_analyzer
from app.services.github_analyzer import analyze_github
from app.services.skill_extractor import EVALUATION_CRITERIA, extract_skills
from app.routes.skills import analyze_skills


class AnalysisRouteTests(unittest.TestCase):
    def test_analysis_response_adds_coverage_without_removing_existing_fields(self):
        github_data = {
            "username": "demo",
            "repo_count": 1,
            "scanned_repo_count": 1,
            "has_more_repositories": False,
            "repositories": [{"name": "python-api", "language": "Python"}],
        }
        resume_file = UploadFile(
            filename="resume.pdf",
            file=BytesIO(b"pdf contents"),
        )

        with patch("app.routes.skills.parse_resume", return_value="Python"):
            with patch("app.routes.skills.analyze_github", return_value=github_data):
                result = analyze_skills("demo", resume_file)

        self.assertIn("github_data", result)
        self.assertIn("skill_map", result)
        self.assertTrue(result["skill_map"]["python"]["evidence_confidence"])
        self.assertEqual(
            result["analysis"]["coverage"]["github_repositories_scanned"],
            1,
        )
        self.assertTrue(result["analysis"]["coverage"]["resume_text_available"])
        self.assertIn("criteria", result["analysis"])


class SkillExtractorTests(unittest.TestCase):
    def test_resume_mentions_use_boundaries_and_have_capped_points(self):
        skill_map = extract_skills(
            "Python, Python. JavaScript. Ongoing work; let's go.",
            {},
        )

        self.assertEqual(skill_map["python"]["resume_mentions"], 2)
        self.assertEqual(skill_map["python"]["resume_points"], 30)
        self.assertEqual(skill_map["javascript"]["score"], 15)
        self.assertEqual(skill_map["go"]["resume_mentions"], 0)

    def test_project_metadata_is_evidence_but_forks_are_excluded(self):
        skill_map = extract_skills(
            "",
            {
                "repositories": [
                    {
                        "name": "web-client",
                        "description": "A React interface",
                        "topics": ["react"],
                        "language": "JavaScript",
                        "html_url": "https://github.com/user/web-client",
                    },
                    {
                        "name": "forked-react-app",
                        "description": "React project",
                        "topics": ["react"],
                        "language": "JavaScript",
                        "fork": True,
                    },
                ]
            },
        )

        self.assertEqual(skill_map["react"]["score"], 8)
        self.assertEqual(skill_map["react"]["github_metadata_repositories"], 1)
        self.assertEqual(skill_map["react"]["github_repositories"], 1)
        self.assertEqual(skill_map["javascript"]["github_language_repositories"], 1)
        self.assertEqual(skill_map["angular"]["score"], 0)

    def test_score_is_bounded_and_evidence_examples_are_capped(self):
        repositories = [
            {
                "name": f"python-project-{index}",
                "description": "Python application",
                "language": "Python",
            }
            for index in range(6)
        ]
        python = extract_skills(
            "Python Python Python",
            {"repositories": repositories},
        )["python"]

        self.assertEqual(python["score"], 100)
        self.assertEqual(python["github_repositories"], 6)
        self.assertEqual(len(python["evidence"]["repositories"]), 5)

    def test_legacy_language_summary_remains_supported(self):
        python = extract_skills(
            "",
            {"languages": {"Python": 3}},
        )["python"]

        self.assertEqual(python["github"], 3)
        self.assertEqual(python["github_points"], 35)

    def test_evidence_confidence_reflects_source_coverage_not_proficiency(self):
        skill_map = extract_skills(
            "Python Python",
            {
                "repositories": [
                    {"name": "api-one", "language": "Python"},
                    {"name": "api-two", "language": "Python"},
                ]
            },
        )

        self.assertEqual(skill_map["python"]["evidence_confidence"]["level"], "stronger")
        self.assertFalse(
            skill_map["python"]["evidence_confidence"]["is_statistical_probability"]
        )
        self.assertEqual(
            skill_map["angular"]["evidence_confidence"]["level"],
            "insufficient",
        )

    def test_evidence_confidence_distinguishes_single_and_cross_source_matches(self):
        skill_map = extract_skills(
            "React JavaScript",
            {"repositories": [{"name": "frontend", "language": "JavaScript"}]},
        )

        self.assertEqual(
            skill_map["react"]["evidence_confidence"]["level"],
            "limited",
        )
        self.assertEqual(
            skill_map["javascript"]["evidence_confidence"]["level"],
            "moderate",
        )

    def test_evaluation_criteria_disclose_unmeasured_dimensions(self):
        criteria = {item["id"]: item for item in EVALUATION_CRITERIA}

        self.assertEqual(criteria["resume_mentions"]["points_per_unit"], 15)
        self.assertEqual(criteria["repository_metadata"]["max_points"], 20)
        self.assertFalse(criteria["proficiency_depth"]["measured"])
        self.assertFalse(criteria["recency"]["measured"])


class GitHubAnalyzerTests(unittest.TestCase):
    @staticmethod
    def response(data):
        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return data

        return FakeResponse()

    def test_fetches_profile_and_multiple_repository_pages(self):
        repos = [
            {
                "name": f"project-{index}",
                "language": "Python" if index == 0 else "JavaScript",
                "topics": ["api"],
                "description": "sample project",
                "updated_at": "2026-01-01T00:00:00Z",
                "stargazers_count": 2,
                "forks_count": 1,
                "fork": False,
                "archived": False,
                "html_url": f"https://github.com/user/project-{index}",
            }
            for index in range(100)
        ]
        second_page = [dict(repos[0], name="last-project")]
        fake_responses = [
            self.response({"login": "user", "public_repos": 101, "followers": 4}),
            self.response(repos),
            self.response(second_page),
        ]

        with patch(
            "app.services.github_analyzer.requests.get",
            side_effect=fake_responses,
        ) as get:
            result = analyze_github("user")

        self.assertEqual(result["scanned_repo_count"], 101)
        self.assertEqual(result["repo_count"], 101)
        self.assertEqual(result["languages"], {"JavaScript": 99, "Python": 2})
        self.assertEqual(result["total_stars"], 202)
        self.assertFalse(result["has_more_repositories"])
        self.assertEqual(get.call_count, 3)
        self.assertEqual(get.call_args_list[2].kwargs["params"]["page"], 2)

    def test_rejects_invalid_username_before_network_call(self):
        with patch("app.services.github_analyzer.requests.get") as get:
            with self.assertRaises(HTTPException) as raised:
                analyze_github("invalid username")

        self.assertEqual(raised.exception.status_code, 422)
        get.assert_not_called()

    def test_profile_cache_avoids_repeat_requests_and_returns_copies(self):
        github_analyzer._PROFILE_CACHE.pop("cache-copy-test", None)
        fake_responses = [
            self.response({"login": "cache-copy-test", "public_repos": 1}),
            self.response(
                [
                    {
                        "name": "sample",
                        "language": "Python",
                        "topics": [],
                        "html_url": "https://github.com/user/sample",
                    }
                ]
            ),
        ]
        try:
            with patch(
                "app.services.github_analyzer.requests.get",
                side_effect=fake_responses,
            ) as get:
                first = analyze_github("cache-copy-test")
                first["repositories"].clear()
                second = analyze_github("cache-copy-test")

            self.assertEqual(get.call_count, 2)
            self.assertEqual(len(second["repositories"]), 1)
        finally:
            github_analyzer._PROFILE_CACHE.pop("cache-copy-test", None)

    def test_unauthenticated_rate_limit_suggests_setting_a_token(self):
        response = requests.Response()
        response.status_code = 403
        response.headers["X-RateLimit-Remaining"] = "0"
        response.url = "https://api.github.com/users/demo"
        response._content = b'{"message":"API rate limit exceeded"}'
        request = requests.Request("GET", response.url).prepare()
        response.request = request

        with patch.dict(os.environ, {"GITHUB_TOKEN": ""}):
            with patch(
                "app.services.github_analyzer.requests.get",
                return_value=response,
            ):
                with self.assertRaises(HTTPException) as raised:
                    github_analyzer._request_json(response.url)

        self.assertIn("unauthenticated", raised.exception.detail)
        self.assertIn("GITHUB_TOKEN", raised.exception.detail)

    def test_invalid_token_is_not_reported_as_a_rate_limit(self):
        response = requests.Response()
        response.status_code = 401
        response.url = "https://api.github.com/users/demo"
        response._content = b'{"message":"Bad credentials"}'
        response.request = requests.Request("GET", response.url).prepare()

        with patch.dict(os.environ, {"GITHUB_TOKEN": "invalid-for-test"}):
            with patch(
                "app.services.github_analyzer.requests.get",
                return_value=response,
            ):
                with self.assertRaises(HTTPException) as raised:
                    github_analyzer._request_json(response.url)

        self.assertIn("rejected", raised.exception.detail)
        self.assertNotIn("rate limit", raised.exception.detail.lower())


if __name__ == "__main__":
    unittest.main()
