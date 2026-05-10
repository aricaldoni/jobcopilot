"""Job analysis endpoint — POST /analysis/analyze."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.limiter import limiter
from app.models.application import Application
from app.models.base_cv import BaseCV
from app.models.user import User
from app.schemas.analysis import JobAnalysisRequest, JobAnalysisResponse
from app.services.claude import analyze_job_description
from app.services.google import push_to_drive

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/analyze", response_model=JobAnalysisResponse)
@limiter.limit(settings.analyze_rate_limit)
async def analyze_job(
    request: Request,
    body: JobAnalysisRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobAnalysisResponse:
    """Analyze a job description against the user's active CV."""

    # Fetch user's active base CV
    cv_result = await db.execute(
        select(BaseCV).where(
            BaseCV.user_id == user.id,
            BaseCV.is_active.is_(True),
        )
    )
    base_cv = cv_result.scalar_one_or_none()
    if base_cv is None:
        raise HTTPException(status_code=400, detail="No base CV configured for this user")

    # Call Claude
    analysis, token_usage = await analyze_job_description(body, base_cv.content)

    # Persist result
    application = Application(
        user_id=user.id,
        company=analysis.company,
        job_title=analysis.jobTitle,
        job_url=body.url,
        job_description=body.job_description,
        fit_score=analysis.fit.score,
        fit_summary=analysis.fit.summary,
        fit_strengths=analysis.fit.strengths,
        fit_gaps=analysis.fit.gaps,
        tailored_cv=analysis.cv,
        cover_letter=analysis.coverLetter,
        language=analysis.language,
        sufficient=analysis.sufficient,
        analysis_result=analysis.model_dump(),
        claude_input_tokens=token_usage["input_tokens"],
        claude_output_tokens=token_usage["output_tokens"],
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)

    # Push to Google Drive/Sheets if the user has connected their account
    if user.google_refresh_token and user.drive_folder_id and user.sheet_id:
        background_tasks.add_task(
            push_to_drive,
            refresh_token=user.google_refresh_token,
            folder_id=user.drive_folder_id,
            sheet_id=user.sheet_id,
            tailored_cv=analysis.cv,
            cover_letter=analysis.coverLetter,
            company=analysis.company,
            job_title=analysis.jobTitle,
            fit_score=analysis.fit.score,
            language=analysis.language,
            job_url=str(body.url) if body.url else None,
            application_id=application.id,
        )

    return analysis
