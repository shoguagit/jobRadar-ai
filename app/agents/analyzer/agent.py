import json
from anthropic import AsyncAnthropic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import JobOffer, JobScore, User
from app.agents.analyzer.prompts import ANALYZER_SYSTEM_PROMPT, build_analyzer_prompt
from app.core.config import settings
import structlog

logger = structlog.get_logger()

client = AsyncAnthropic(api_key=settings.anthropic_api_key)


async def analyze_single_job(
    job: JobOffer,
    user: User,
) -> dict:
    """
    Llama a Claude para analizar una oferta vs el perfil del usuario.
    Devuelve el resultado parseado como dict.
    """
    job_dict = {
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "description": job.description,
    }

    user_profile = {
        "job_title": user.job_title,
        "skills": user.skills,
        "location_preference": user.location_preference,
        "min_salary": user.min_salary,
    }

    prompt = build_analyzer_prompt(job_dict, user_profile)

    try:
        response = await client.messages.create(
            model=settings.anthropic_model,
            max_tokens=settings.anthropic_max_tokens,
            system=ANALYZER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw_text = response.content[0].text.strip()

        # limpiar posibles backticks si Claude los incluyó
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]

        result = json.loads(raw_text)

        logger.info(
            "analyzer_result",
            job_id=job.id,
            job_title=job.title,
            score=result.get("score"),
        )
        return result

    except json.JSONDecodeError as e:
        logger.error("analyzer_json_error", job_id=job.id, error=str(e), raw=raw_text[:200])
        return {"score": 0.0, "match_reasons": [], "missing_skills": [], "highlights": "Error al parsear respuesta"}
    except Exception as e:
        logger.error("analyzer_error", job_id=job.id, error=str(e))
        return {"score": 0.0, "match_reasons": [], "missing_skills": [], "highlights": "Error al analizar"}


async def run_analyzer_agent(
    db: AsyncSession,
    user: User,
    min_score: float = 0.5,
    limit: int = 10,
) -> dict:
    from app.services.vector_store import search_similar_jobs

    # construir query del perfil del usuario
    profile_query = f"{user.job_title} {user.skills} {user.location_preference}"

    # ofertas ya analizadas para este usuario
    scored_subquery = select(JobScore.job_offer_id).where(JobScore.user_id == user.id)

    # buscar por similitud semántica primero
    similar_job_ids = search_similar_jobs(
        query_text=profile_query,
        n_results=limit * 2,  # traemos el doble para tener margen
    )

    if similar_job_ids:
        # usar los IDs de ChromaDB
        result = await db.execute(
            select(JobOffer)
            .where(JobOffer.id.in_(similar_job_ids))
            .where(JobOffer.is_duplicate == False)
            .where(JobOffer.id.not_in(scored_subquery))
            .limit(limit)
        )
    else:
        # fallback: tomar las más recientes si ChromaDB está vacío
        result = await db.execute(
            select(JobOffer)
            .where(JobOffer.is_duplicate == False)
            .where(JobOffer.id.not_in(scored_subquery))
            .limit(limit)
        )

    jobs = result.scalars().all()

    if not jobs:
        logger.info("analyzer_no_jobs", user_id=user.id)
        return {"analyzed": 0, "matches": 0, "top_score": 0.0}

    logger.info("analyzer_start", user_id=user.id, jobs_to_analyze=len(jobs))

    analyzed = 0
    matches = 0
    top_score = 0.0

    for job in jobs:
        analysis = await analyze_single_job(job, user)
        score = float(analysis.get("score", 0.0))

        job_score = JobScore(
            user_id=user.id,
            job_offer_id=job.id,
            score=score,
            match_reasons=json.dumps({
                "reasons": analysis.get("match_reasons", []),
                "missing": analysis.get("missing_skills", []),
                "highlights": analysis.get("highlights", ""),
            }, ensure_ascii=False),
            notified=False,
        )
        db.add(job_score)
        await db.flush()

        analyzed += 1
        if score >= min_score:
            matches += 1
        if score > top_score:
            top_score = score

    summary = {
        "analyzed": analyzed,
        "matches": matches,
        "top_score": round(top_score, 2),
        "min_score_threshold": min_score,
    }

    logger.info("analyzer_complete", user_id=user.id, **summary)
    return summary