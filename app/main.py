import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.github import router as github_router
from app.routes.newsletter import router as newsletter_router
from app.routes.resume import router as resume_router
from app.routes.skills import router as skills_router

app = FastAPI()

allowed_origins = [
    origin.strip().rstrip("/")
    for origin in os.environ.get(
        "SKILLSIGNAL_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(github_router)
app.include_router(newsletter_router)
app.include_router(resume_router)
app.include_router(skills_router)

@app.get("/")
def root():
    return {"status": "SkillSignal API running"}