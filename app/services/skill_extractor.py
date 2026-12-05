import re
from functools import lru_cache


SKILL_CATALOG = {
    "html": {
        "label": "HTML",
        "category": "Frontend",
        "terms": ("html", "html5"),
        "languages": ("html",),
    },
    "css": {
        "label": "CSS",
        "category": "Frontend",
        "terms": ("css", "css3"),
        "languages": ("css",),
    },
    "javascript": {
        "label": "JavaScript",
        "category": "Frontend",
        "terms": ("javascript", "ecmascript"),
        "languages": ("javascript",),
    },
    "typescript": {
        "label": "TypeScript",
        "category": "Frontend",
        "terms": ("typescript",),
        "languages": ("typescript",),
    },
    "react": {
        "label": "React",
        "category": "Frontend",
        "terms": ("react", "react.js"),
    },
    "nextjs": {
        "label": "Next.js",
        "category": "Frontend",
        "terms": ("next.js", "nextjs"),
    },
    "vue": {
        "label": "Vue",
        "category": "Frontend",
        "terms": ("vue.js", "vuejs"),
    },
    "angular": {
        "label": "Angular",
        "category": "Frontend",
        "terms": ("angular", "angular.js"),
    },
    "python": {
        "label": "Python",
        "category": "Backend",
        "terms": ("python",),
        "languages": ("python",),
    },
    "fastapi": {
        "label": "FastAPI",
        "category": "Backend",
        "terms": ("fastapi",),
    },
    "django": {
        "label": "Django",
        "category": "Backend",
        "terms": ("django",),
    },
    "flask": {
        "label": "Flask",
        "category": "Backend",
        "terms": ("flask",),
    },
    "node": {
        "label": "Node.js",
        "category": "Backend",
        "terms": ("node.js", "nodejs", "node js"),
    },
    "express": {
        "label": "Express",
        "category": "Backend",
        "terms": ("express.js", "expressjs"),
    },
    "java": {
        "label": "Java",
        "category": "Backend",
        "terms": ("java",),
        "languages": ("java",),
    },
    "spring": {
        "label": "Spring",
        "category": "Backend",
        "terms": ("spring boot", "spring framework"),
    },
    "csharp": {
        "label": "C#",
        "category": "Backend",
        "terms": ("c#", "c sharp"),
        "languages": ("c#",),
    },
    "dotnet": {
        "label": ".NET",
        "category": "Backend",
        "terms": (".net", "dotnet", ".net core"),
    },
    "go": {
        "label": "Go",
        "category": "Backend",
        "terms": ("golang", "go programming language"),
        "languages": ("go",),
    },
    "ruby": {
        "label": "Ruby",
        "category": "Backend",
        "terms": ("ruby",),
        "languages": ("ruby",),
    },
    "php": {
        "label": "PHP",
        "category": "Backend",
        "terms": ("php",),
        "languages": ("php",),
    },
    "restapi": {
        "label": "REST APIs",
        "category": "Backend",
        "terms": ("rest api", "restful api"),
    },
    "graphql": {
        "label": "GraphQL",
        "category": "Backend",
        "terms": ("graphql",),
    },
    "sql": {
        "label": "SQL",
        "category": "Data",
        "terms": ("sql", "structured query language"),
        "languages": ("sql", "plpgsql"),
    },
    "postgresql": {
        "label": "PostgreSQL",
        "category": "Data",
        "terms": ("postgresql", "postgres"),
    },
    "mysql": {
        "label": "MySQL",
        "category": "Data",
        "terms": ("mysql",),
    },
    "mongodb": {
        "label": "MongoDB",
        "category": "Data",
        "terms": ("mongodb", "mongo db"),
    },
    "redis": {
        "label": "Redis",
        "category": "Data",
        "terms": ("redis",),
    },
    "pandas": {
        "label": "Pandas",
        "category": "Data",
        "terms": ("pandas",),
    },
    "numpy": {
        "label": "NumPy",
        "category": "Data",
        "terms": ("numpy",),
    },
    "pytorch": {
        "label": "PyTorch",
        "category": "Data",
        "terms": ("pytorch", "torch"),
    },
    "tensorflow": {
        "label": "TensorFlow",
        "category": "Data",
        "terms": ("tensorflow",),
    },
    "docker": {
        "label": "Docker",
        "category": "Cloud",
        "terms": ("docker",),
        "languages": ("dockerfile",),
    },
    "kubernetes": {
        "label": "Kubernetes",
        "category": "Cloud",
        "terms": ("kubernetes", "k8s"),
    },
    "aws": {
        "label": "AWS",
        "category": "Cloud",
        "terms": ("aws", "amazon web services"),
    },
    "azure": {
        "label": "Azure",
        "category": "Cloud",
        "terms": ("microsoft azure", "azure"),
    },
    "gcp": {
        "label": "Google Cloud",
        "category": "Cloud",
        "terms": ("google cloud", "gcp"),
    },
    "terraform": {
        "label": "Terraform",
        "category": "Cloud",
        "terms": ("terraform",),
    },
    "cicd": {
        "label": "CI/CD",
        "category": "Cloud",
        "terms": ("ci/cd", "continuous integration", "continuous delivery"),
    },
    "linux": {
        "label": "Linux",
        "category": "Cloud",
        "terms": ("linux",),
    },
    "git": {
        "label": "Git",
        "category": "Quality",
        "terms": ("git", "git version control"),
    },
    "testing": {
        "label": "Automated testing",
        "category": "Quality",
        "terms": ("automated testing", "unit testing", "integration testing"),
    },
    "pytest": {
        "label": "Pytest",
        "category": "Quality",
        "terms": ("pytest",),
    },
    "jest": {
        "label": "Jest",
        "category": "Quality",
        "terms": ("jest",),
    },
    "playwright": {
        "label": "Playwright",
        "category": "Quality",
        "terms": ("playwright",),
    },
}

RESUME_POINTS_PER_MENTION = 15
MAX_RESUME_POINTS = 45
LANGUAGE_POINTS_PER_REPOSITORY = 12
MAX_LANGUAGE_POINTS = 35
METADATA_POINTS_PER_REPOSITORY = 8
MAX_METADATA_POINTS = 20
MAX_EVIDENCE_REPOSITORIES = 5


@lru_cache(maxsize=128)
def _term_pattern(term: str):
    escaped = re.escape(term.lower())
    return re.compile(r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])")


def _find_terms(text: str, terms: tuple[str, ...]) -> tuple[int, list[str]]:
    occurrences = []
    for term in terms:
        occurrences.extend(
            (match.start(), match.end(), term)
            for match in _term_pattern(term).finditer(text)
        )

    accepted = []
    for occurrence in sorted(
        occurrences,
        key=lambda item: (item[0], -(item[1] - item[0])),
    ):
        if accepted and occurrence[0] < accepted[-1][1]:
            continue
        accepted.append(occurrence)

    matched_terms = sorted({term for _, _, term in accepted})
    return len(accepted), matched_terms


def _language_repository_count(github_data: dict, languages: tuple[str, ...]) -> int:
    repositories = github_data.get("repositories")
    if isinstance(repositories, list) and repositories:
        return sum(
            1
            for repo in repositories
            if isinstance(repo, dict)
            and not repo.get("fork")
            and str(repo.get("language") or "").lower() in languages
        )

    language_counts = github_data.get("languages", {})
    if not isinstance(language_counts, dict):
        return 0
    return sum(
        max(count, 0)
        for language, count in language_counts.items()
        if str(language).lower() in languages and isinstance(count, int)
    )


def extract_skills(resume_text: str, github_data: dict) -> dict:
    resume_text = resume_text.lower() if isinstance(resume_text, str) else ""
    github_data = github_data if isinstance(github_data, dict) else {}
    repositories = github_data.get("repositories", [])
    repositories = repositories if isinstance(repositories, list) else []
    skill_map = {}

    for skill, definition in SKILL_CATALOG.items():
        resume_mentions, resume_terms = _find_terms(resume_text, definition["terms"])
        resume_points = min(
            resume_mentions * RESUME_POINTS_PER_MENTION,
            MAX_RESUME_POINTS,
        )
        language_count = _language_repository_count(
            github_data,
            definition.get("languages", ()),
        )

        metadata_count = 0
        github_repository_count = 0
        evidence_repositories = []
        for repo in repositories:
            if not isinstance(repo, dict) or repo.get("fork"):
                continue

            repo_text = " ".join(
                [
                    str(repo.get("name") or ""),
                    str(repo.get("description") or ""),
                    " ".join(
                        topic
                        for topic in repo.get("topics", [])
                        if isinstance(topic, str)
                    )
                    if isinstance(repo.get("topics"), list)
                    else "",
                ]
            ).lower()
            matched_count, matched_terms = _find_terms(repo_text, definition["terms"])
            language_match = (
                str(repo.get("language") or "").lower()
                in definition.get("languages", ())
            )
            if matched_count:
                metadata_count += 1
            if not matched_count and not language_match:
                continue

            github_repository_count += 1
            signals = []
            if language_match:
                signals.append("primary language")
            if matched_count:
                signals.append("repository metadata")
            if len(evidence_repositories) < MAX_EVIDENCE_REPOSITORIES:
                evidence_repositories.append(
                    {
                        "name": str(repo.get("name") or ""),
                        "url": str(repo.get("html_url") or ""),
                        "language": repo.get("language"),
                        "updated_at": repo.get("updated_at"),
                        "signals": signals,
                        "matched_terms": matched_terms,
                    }
                )

        language_points = min(
            language_count * LANGUAGE_POINTS_PER_REPOSITORY,
            MAX_LANGUAGE_POINTS,
        )
        metadata_points = min(
            metadata_count * METADATA_POINTS_PER_REPOSITORY,
            MAX_METADATA_POINTS,
        )
        if not repositories:
            github_repository_count = language_count

        skill_map[skill] = {
            "label": definition["label"],
            "category": definition["category"],
            "score": min(resume_points + language_points + metadata_points, 100),
            "resume": resume_mentions > 0,
            "github": language_count,
            "resume_mentions": resume_mentions,
            "resume_points": resume_points,
            "github_language_repositories": language_count,
            "github_metadata_repositories": metadata_count,
            "github_repositories": github_repository_count,
            "github_points": language_points + metadata_points,
            "evidence": {
                "resume_terms": resume_terms,
                "github_language_points": language_points,
                "github_metadata_points": metadata_points,
                "repositories": evidence_repositories,
            },
        }

    return skill_map
