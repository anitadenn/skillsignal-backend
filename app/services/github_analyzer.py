import re

import requests
from fastapi import HTTPException

def analyze_github(username: str):
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        raise HTTPException(status_code=422, detail="Enter a valid GitHub username.")

    url = f"https://api.github.com/users/{username}/repos"
    try:
        response = requests.get(url, timeout=(3, 10))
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
        status_code = exc.response.status_code if exc.response is not None else 502
        if status_code == 404:
            raise HTTPException(status_code=404, detail="GitHub user not found.") from exc
        if status_code == 403:
            raise HTTPException(
                status_code=503,
                detail="GitHub is rate limiting requests. Please try again shortly.",
            ) from exc
        raise HTTPException(status_code=502, detail="GitHub could not be reached.") from exc

    repos = response.json()
    languages = {}

    for repo in repos:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1

    return {
        "repo_count": len(repos),
        "languages": languages
    }