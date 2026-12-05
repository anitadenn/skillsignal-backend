import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.services.github_analyzer import analyze_github
from app.services.skill_extractor import extract_skills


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
        from app.services import github_analyzer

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


if __name__ == "__main__":
    unittest.main()
