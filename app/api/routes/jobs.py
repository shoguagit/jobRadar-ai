import json
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.db.models import User, JobOffer, JobScore
from app.api.dependencies import get_current_user
from app.agents.scraper.agent import run_scraper_agent
from app.schemas.job import JobOfferResponse, SearchJobsRequest
from sqlalchemy import select, desc
import structlog

logger = structlog.get_logger()
router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/scrape")
async def trigger_scrape(
    request: SearchJobsRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Dispara el scraper manualmente.
    Corre en background para no bloquear el response.
    """
    async def run():
        result = await run_scraper_agent(
            db=db,
            queries=[request.query],
            location=request.location or "Chile",
        )
        logger.info("manual_scrape_done", user_id=current_user.id, result=result)

    background_tasks.add_task(run)

    return {
        "message": "Scraping iniciado en background",
        "query": request.query,
        "location": request.location,
    }


@router.get("/", response_model=list[JobOfferResponse])
async def list_jobs(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista las ofertas scrapeadas más recientes."""
    result = await db.execute(
        select(JobOffer)
        .where(JobOffer.is_duplicate == False)
        .order_by(desc(JobOffer.scraped_at))
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()

from app.agents.analyzer.agent import run_analyzer_agent
from app.schemas.job import JobScoreResponse
from sqlalchemy.orm import selectinload


@router.post("/analyze")
async def trigger_analyze(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Analiza las ofertas pendientes con Claude API."""
    async def run():
        result = await run_analyzer_agent(db=db, user=current_user)
        logger.info("manual_analyze_done", user_id=current_user.id, result=result)

    background_tasks.add_task(run)
    return {"message": "Análisis iniciado en background"}


@router.get("/matches", response_model=list[dict])
async def get_matches(
    min_score: float = 0.5,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Devuelve las ofertas con mejor match para el usuario."""
    result = await db.execute(
        select(JobScore)
        .options(selectinload(JobScore.job_offer))
        .where(JobScore.user_id == current_user.id)
        .where(JobScore.score >= min_score)
        .order_by(JobScore.score.desc())
        .limit(limit)
    )
    scores = result.scalars().all()

    return [
        {
            "score": round(s.score, 2),
            "highlights": json.loads(s.match_reasons).get("highlights", "") if s.match_reasons else "",
            "match_reasons": json.loads(s.match_reasons).get("reasons", []) if s.match_reasons else [],
            "missing_skills": json.loads(s.match_reasons).get("missing", []) if s.match_reasons else [],
            "job": {
                "id": s.job_offer.id,
                "title": s.job_offer.title,
                "company": s.job_offer.company,
                "location": s.job_offer.location,
                "url": s.job_offer.url,
            }
        }
        for s in scores
    ]

from app.agents.notifier.agent import run_notifier_agent


@router.post("/notify")
async def trigger_notify(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Genera y envía el digest de ofertas por email."""
    async def run():
        result = await run_notifier_agent(db=db, user=current_user)
        logger.info("notify_done", user_id=current_user.id, result=result)

    background_tasks.add_task(run)
    return {"message": "Generando digest en background"}


@router.get("/digest/preview")
async def preview_digest(
    min_score: float = 0.6,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Previsualiza el digest sin enviar email."""
    result = await run_notifier_agent(db=db, user=current_user, min_score=min_score)
    return result