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

EVALUATION_CRITERIA = [
    {
        "id": "resume_mentions",
        "title": "Résumé mentions",
        "dimension": "Technical evidence",
        "measured": True,
        "points_per_unit": RESUME_POINTS_PER_MENTION,
        "max_points": MAX_RESUME_POINTS,
        "unit": "distinct matching mention",
        "evidence": "Skill phrases found in the extracted résumé text.",
        "explanation": (
            "Each distinct keyword match adds points, up to three matches. "
            "This confirms a mention, not the context, accuracy, or depth of experience."
        ),
    },
    {
        "id": "primary_language_repositories",
        "title": "Repository primary languages",
        "dimension": "Practical-application proxy",
        "measured": True,
        "points_per_unit": LANGUAGE_POINTS_PER_REPOSITORY,
        "max_points": MAX_LANGUAGE_POINTS,
        "unit": "non-fork repository",
        "evidence": "GitHub's primary-language label for a repository.",
        "explanation": (
            "A language label is a broad project signal. It does not inspect source "
            "code, authorship, code quality, or the user's contribution."
        ),
    },
    {
        "id": "repository_metadata",
        "title": "Repository project descriptions",
        "dimension": "Practical-application proxy",
        "measured": True,
        "points_per_unit": METADATA_POINTS_PER_REPOSITORY,
        "max_points": MAX_METADATA_POINTS,
        "unit": "non-fork repository",
        "evidence": "Matching skill phrases in repository names, descriptions, or topics.",
        "explanation": (
            "Matching project metadata adds points once per repository. Metadata can "
            "be incomplete or inaccurate and is not proof that the project implements the skill."
        ),
    },
    {
        "id": "consistency",
        "title": "Repeated signals",
        "dimension": "Consistency",
        "measured": True,
        "points_per_unit": None,
        "max_points": None,
        "unit": "existing scoring caps",
        "evidence": "Multiple résumé matches and matching non-fork repositories.",
        "explanation": (
            "Repeated matches increase the measured components until their caps. "
            "No separate consistency bonus is added."
        ),
    },
    {
        "id": "evidence_sources",
        "title": "Evidence source coverage",
        "dimension": "Evidence quality",
        "measured": True,
        "points_per_unit": None,
        "max_points": None,
        "unit": "not scored",
        "evidence": "Whether matching signals came from the résumé, GitHub, or both.",
        "explanation": (
            "Source coverage informs the evidence-coverage label only. It does not "
            "add score points or verify the source content."
        ),
    },
    {
        "id": "proficiency_depth",
        "title": "Proficiency and depth",
        "dimension": "Depth of experience",
        "measured": False,
        "points_per_unit": None,
        "max_points": None,
        "unit": None,
        "evidence": "Not measured by this keyword and metadata analyzer.",
        "explanation": (
            "The score cannot determine beginner, working, or advanced proficiency, "
            "years of experience, or ability to work independently."
        ),
    },
    {
        "id": "code_quality_and_contributions",
        "title": "Code quality and individual contribution",
        "dimension": "Evidence quality",
        "measured": False,
        "points_per_unit": None,
        "max_points": None,
        "unit": None,
        "evidence": "Repository source code, commit history, and authorship are not inspected.",
        "explanation": (
            "Repository presence does not establish who wrote the code or how well it works."
        ),
    },
    {
        "id": "recency",
        "title": "Skill recency",
        "dimension": "Recency",
        "measured": False,
        "points_per_unit": None,
        "max_points": None,
        "unit": None,
        "evidence": "Repository update dates are shown for context but do not change scores.",
        "explanation": "An update date is not a reliable measure of when or how a skill was used.",
    },
]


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


def _evidence_confidence(
    resume_mentions: int,
    github_repositories: int,
) -> dict:
    has_resume = resume_mentions > 0
    has_github = github_repositories > 0
    source_count = int(has_resume) + int(has_github)

    if source_count == 0:
        level = "insufficient"
        explanation = "No matching evidence was found in the supplied résumé or scanned public repositories."
    elif source_count == 2 and (resume_mentions >= 2 or github_repositories >= 2):
        level = "stronger"
        explanation = "Matching signals appear in both sources, with repeated matches in at least one source."
    elif source_count == 2 or resume_mentions >= 2 or github_repositories >= 2:
        level = "moderate"
        explanation = "There is more than one matching signal or source, but the evidence is still keyword-based."
    else:
        level = "limited"
        explanation = "Only one matching signal was found. Treat this as a prompt to review the evidence, not a proficiency judgment."

    return {
        "level": level,
        "source_count": source_count,
        "explanation": explanation,
        "is_statistical_probability": False,
    }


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
            "evidence_confidence": _evidence_confidence(
                resume_mentions,
                github_repository_count,
            ),
            "evidence": {
                "resume_terms": resume_terms,
                "github_language_points": language_points,
                "github_metadata_points": metadata_points,
                "repositories": evidence_repositories,
            },
        }

    return skill_map
