"""Application history Pydantic schemas."""

from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class ApplicationListItem(BaseModel):
    """Lightweight item for GET /applications list view."""

    id: UUID
    company: str
    job_title: str
    job_url: Optional[str] = None
    fit_score: str
    language: str
    sufficient: bool
    application_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationDetail(ApplicationListItem):
    """Full detail for GET /applications/{id}."""

    job_description: str
    fit_summary: Optional[str] = None
    fit_strengths: List[str] = []
    fit_gaps: List[str] = []
    tailored_cv: Optional[str] = None
    cover_letter: Optional[str] = None
    drive_subfolder_id: Optional[str] = None
    drive_cv_doc_id: Optional[str] = None
    drive_cover_letter_doc_id: Optional[str] = None
    claude_input_tokens: Optional[int] = None
    claude_output_tokens: Optional[int] = None
    updated_at: datetime
