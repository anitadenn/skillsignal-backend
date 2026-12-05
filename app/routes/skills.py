from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.services.github_analyzer import analyze_github
from app.services.resume_parser import (
    InvalidResumeError,
    ResumeTooLargeError,
    MAX_RESUME_SIZE,
    parse_resume,
)
from app.services.skill_extractor import EVALUATION_CRITERIA, extract_skills

router = APIRouter()

@router.post("/analyze")
def analyze_skills(
    github_username: str = Form(...),
    resume_file: UploadFile = File(...)
):
    contents = resume_file.file.read(MAX_RESUME_SIZE + 1)
    try:
        resume_text = parse_resume(contents)
    except ResumeTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except InvalidResumeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    github_data = analyze_github(github_username)
    skill_map = extract_skills(resume_text, github_data)

    return {
        "github_data": github_data,
        "skill_map": skill_map,
        "analysis": {
            "score_scale": 100,
            "score_description": (
                "Heuristic evidence points from keyword matches, not a proficiency percentage."
            ),
            "criteria": EVALUATION_CRITERIA,
            "coverage": {
                "resume_text_available": bool(resume_text.strip()),
                "resume_extracted_characters": len(resume_text),
                "github_repositories_scanned": int(
                    github_data.get("scanned_repo_count", 0) or 0
                ),
                "github_public_repositories": int(
                    github_data.get("repo_count", 0) or 0
                ),
                "github_scan_truncated": bool(
                    github_data.get("has_more_repositories", False)
                ),
            },
            "limitations": [
                "Keyword matches can miss context, synonyms, and skills that are not named explicitly.",
                "GitHub signals are based on public repository language and metadata, not source-code inspection.",
                "The analyzer does not verify claims, authorship, code quality, proficiency, or recency.",
                "Private repositories and profiles are not included.",
            ],
        },
    }