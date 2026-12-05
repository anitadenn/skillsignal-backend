from fastapi import APIRouter, File, HTTPException, UploadFile
from app.services.resume_parser import (
    InvalidResumeError,
    ResumeTooLargeError,
    MAX_RESUME_SIZE,
    parse_resume,
)

router = APIRouter()

@router.post("/resume")
def upload_resume(file: UploadFile = File(...)):
    contents = file.file.read(MAX_RESUME_SIZE + 1)
    try:
        text = parse_resume(contents)
    except ResumeTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except InvalidResumeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"extracted_text": text[:1000]}