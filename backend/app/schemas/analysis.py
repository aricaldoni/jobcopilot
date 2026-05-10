from typing import List, Optional

from pydantic import BaseModel, Field

from app.config import settings


class JobAnalysisRequest(BaseModel):
    job_description: str = Field(
        ...,
        min_length=1,
        max_length=settings.max_jd_characters,
        description=f"Job description text (max {settings.max_jd_characters} characters)",
    )
    url: Optional[str] = None


class FitAnalysis(BaseModel):
    score: str          # "STRONG" | "MODERATE" | "WEAK" | "INSUFFICIENT"
    summary: str
    strengths: List[str]
    gaps: List[str]


class JobAnalysisResponse(BaseModel):
    sufficient: bool
    language: str       # "es" | "en" | "pt"
    company: str
    jobTitle: str
    fit: FitAnalysis
    cv: str
    coverLetter: str
