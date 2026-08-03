import time
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import JobOffer, ScraperLog
from app.services.jsearch_client import search_jobs, parse_job
from app.services.vector_store import embed_job_offer, is_duplicate
from app.core.config import settings
import structlog

logger = structlog.get_logger()

DEFAULT_QUERIES = [
    "Data Engineer",
    "Cloud Engineer",
    "AI Engineer",
    "ML Engineer",
    "Python Developer",
]


async def run_scraper_agent(
    db: AsyncSession,
    queries: list[str] | None = None,
    location: str = "Chile",
) -> dict:
    queries = queries or DEFAULT_QUERIES
    start_time = time.time()

    total_found = 0
    total_new = 0
    total_duplicate = 0
    errors = []

    for query in queries:
        logger.info("scraper_query_start", query=query, location=location)

        try:
            raw_jobs = await search_jobs(query=query, location=location)
            total_found += len(raw_jobs)

            for raw in raw_jobs:
                parsed = parse_job(raw)

                if not parsed["external_id"]:
                    continue

                # 1. Deduplicación por external_id en DB
                result = await db.execute(
                    select(JobOffer).where(
                        JobOffer.external_id == parsed["external_id"]
                    )
                )
                existing = result.scalar_one_or_none()

                if existing:
                    total_duplicate += 1
                    continue

                # 2. Deduplicación semántica por ChromaDB
                title = parsed.get("title", "")
                company = parsed.get("company", "")
                description = parsed.get("description", "")

                if is_duplicate(title, company, description):
                    logger.info("semantic_duplicate", title=title)
                    total_duplicate += 1

                    # guardar en DB como duplicado
                    job = JobOffer(**parsed, is_duplicate=True)
                    db.add(job)
                    continue

                # 3. Nueva oferta — guardar en DB
                job = JobOffer(**parsed)
                db.add(job)
                await db.flush()  # obtener el ID

                # 4. Embedear y guardar en ChromaDB
                chroma_id = embed_job_offer(
                    job_id=job.id,
                    title=title,
                    company=company,
                    description=description,
                )
                job.embedding_id = chroma_id
                total_new += 1

            await db.flush()

        except Exception as e:
            error_msg = f"Query '{query}': {str(e)}"
            errors.append(error_msg)
            logger.error("scraper_query_error", query=query, error=str(e))

    duration = round(time.time() - start_time, 2)

    log_entry = ScraperLog(
        source="jsearch",
        offers_found=total_found,
        offers_new=total_new,
        offers_duplicate=total_duplicate,
        status="error" if errors else "success",
        error_message="; ".join(errors) if errors else None,
        duration_seconds=duration,
    )
    db.add(log_entry)
    await db.flush()

    summary = {
        "status": "error" if errors else "success",
        "queries": queries,
        "location": location,
        "offers_found": total_found,
        "offers_new": total_new,
        "offers_duplicate": total_duplicate,
        "duration_seconds": duration,
        "errors": errors,
    }

    logger.info("scraper_complete", **summary)
    return summary