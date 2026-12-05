from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.services.github_analyzer import analyze_github
from app.services.resume_parser import (
    InvalidResumeError,
    ResumeTooLargeError,
    MAX_RESUME_SIZE,
    parse_resume,
)
from app.services.skill_extractor import extract_skills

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
        "skill_map": skill_map
    }