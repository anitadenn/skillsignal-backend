from copy import deepcopy
import os
import re
from collections import Counter
from threading import Lock
from time import monotonic

import requests
from fastapi import HTTPException

GITHUB_API = "https://api.github.com"
REPOSITORY_PAGE_SIZE = 100
MAX_REPOSITORY_PAGES = 5
CACHE_TTL_SECONDS = 300
MAX_CACHED_PROFILES = 64
_PROFILE_CACHE = {}
_CACHE_LOCK = Lock()


def _get_cached_profile(username: str) -> dict | None:
    now = monotonic()
    with _CACHE_LOCK:
        cached = _PROFILE_CACHE.get(username)
        if not cached:
            return None
        cached_at, profile = cached
        if now - cached_at > CACHE_TTL_SECONDS:
            del _PROFILE_CACHE[username]
            return None
        return deepcopy(profile)


def _cache_profile(username: str, profile: dict) -> None:
    with _CACHE_LOCK:
        expired_users = [
            cached_username
            for cached_username, (cached_at, _) in _PROFILE_CACHE.items()
            if monotonic() - cached_at > CACHE_TTL_SECONDS
        ]
        for cached_username in expired_users:
            del _PROFILE_CACHE[cached_username]

        if len(_PROFILE_CACHE) >= MAX_CACHED_PROFILES:
            oldest_user = min(
                _PROFILE_CACHE,
                key=lambda cached_username: _PROFILE_CACHE[cached_username][0],
            )
            del _PROFILE_CACHE[oldest_user]

        _PROFILE_CACHE[username] = (monotonic(), deepcopy(profile))


def _request_json(url: str, params: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "SkillSignal",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(url, params=params, headers=headers, timeout=(3, 10))
        response.raise_for_status()
    except requests.Timeout as exc:
        raise HTTPException(
            status_code=504,
            detail="GitHub took too long to respond. Please try again.",
        ) from exc
    except requests.ConnectionError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to GitHub. Please try again.",
        ) from exc
    except requests.HTTPError as exc:
        response = exc.response
        status_code = response.status_code if response is not None else 502
        if status_code == 404:
            raise HTTPException(status_code=404, detail="GitHub user not found.") from exc
        if status_code == 401:
            raise HTTPException(
                status_code=503,
                detail=(
                    "GitHub rejected the configured GITHUB_TOKEN. Check that the "
                    "Render environment variable is valid, then redeploy."
                ),
            ) from exc
        if status_code in (403, 429):
            remaining = (
                response.headers.get("X-RateLimit-Remaining")
                if response is not None
                else None
            )
            if status_code == 429 or remaining == "0":
                detail = (
                    "GitHub's unauthenticated API rate limit has been reached. "
                    "Add a GITHUB_TOKEN to the backend hosting environment and redeploy."
                    if not os.environ.get("GITHUB_TOKEN")
                    else "GitHub's API rate limit has been reached. Try again after the limit resets."
                )
            else:
                detail = (
                    "GitHub denied this API request. Check the token's access to "
                    "public profile and repository data, or try again later."
                )
            raise HTTPException(status_code=503, detail=detail) from exc
        raise HTTPException(status_code=502, detail="GitHub could not be reached.") from exc

    try:
        return response.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise HTTPException(
            status_code=502,
            detail="GitHub returned an unreadable response.",
        ) from exc


def _nonnegative_int(value) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def analyze_github(username: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        raise HTTPException(status_code=422, detail="Enter a valid GitHub username.")

    cache_key = username.lower()
    cached_profile = _get_cached_profile(cache_key)
    if cached_profile is not None:
        return cached_profile

    profile = _request_json(f"{GITHUB_API}/users/{username}")
    if not isinstance(profile, dict):
        raise HTTPException(status_code=502, detail="GitHub returned an invalid profile.")

    repositories = []
    for page in range(1, MAX_REPOSITORY_PAGES + 1):
        page_data = _request_json(
            f"{GITHUB_API}/users/{username}/repos",
            params={
                "per_page": REPOSITORY_PAGE_SIZE,
                "page": page,
                "sort": "updated",
                "direction": "desc",
            },
        )
        if not isinstance(page_data, list):
            raise HTTPException(status_code=502, detail="GitHub returned invalid repository data.")

        for repo in page_data:
            if not isinstance(repo, dict):
                continue
            topics = repo.get("topics")
            topics = (
                [topic for topic in topics if isinstance(topic, str)][:20]
                if isinstance(topics, list)
                else []
            )
            html_url = repo.get("html_url")
            if not isinstance(html_url, str) or not html_url.startswith("https://github.com/"):
                html_url = ""
            repositories.append(
                {
                    "name": str(repo.get("name") or "")[:100],
                    "description": str(repo.get("description") or "")[:300],
                    "language": repo.get("language") if isinstance(repo.get("language"), str) else None,
                    "topics": topics,
                    "updated_at": repo.get("updated_at") if isinstance(repo.get("updated_at"), str) else None,
                    "stargazers_count": _nonnegative_int(repo.get("stargazers_count")),
                    "forks_count": _nonnegative_int(repo.get("forks_count")),
                    "fork": bool(repo.get("fork")),
                    "archived": bool(repo.get("archived")),
                    "html_url": html_url,
                }
            )

        if len(page_data) < REPOSITORY_PAGE_SIZE:
            break

    owned_repositories = [repo for repo in repositories if not repo["fork"]]
    languages = Counter(
        repo["language"] for repo in owned_repositories if repo["language"]
    )
    topic_counts = Counter(
        topic.lower()
        for repo in owned_repositories
        for topic in repo["topics"]
    )
    public_repo_count = _nonnegative_int(profile.get("public_repos"))

    result = {
        "username": profile.get("login", username),
        "repo_count": public_repo_count,
        "scanned_repo_count": len(repositories),
        "repository_scan_limit": REPOSITORY_PAGE_SIZE * MAX_REPOSITORY_PAGES,
        "has_more_repositories": public_repo_count > len(repositories),
        "followers": _nonnegative_int(profile.get("followers")),
        "total_stars": sum(repo["stargazers_count"] for repo in repositories),
        "total_forks": sum(repo["forks_count"] for repo in repositories),
        "languages": dict(languages.most_common()),
        "top_topics": [
            {"name": topic, "repositories": count}
            for topic, count in topic_counts.most_common(10)
        ],
        "repositories": repositories,
    }
    _cache_profile(cache_key, result)
    return result
