import asyncio
import sys
sys.path.append(".")

from app.db.database import AsyncSessionLocal
from app.db.models import JobOffer
from app.services.vector_store import embed_job_offer
from sqlalchemy import select


async def main():
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(JobOffer).where(JobOffer.is_duplicate == False)
        )
        jobs = result.scalars().all()
        print(f"Embeddando {len(jobs)} ofertas...")

        for job in jobs:
            chroma_id = embed_job_offer(
                job_id=job.id,
                title=job.title or "",
                company=job.company or "",
                description=job.description or "",
            )
            job.embedding_id = chroma_id
            print(f"  ✅ {job.title[:50]}")

        await db.commit()
        print(f"\n✅ {len(jobs)} ofertas embeddadas en ChromaDB")


if __name__ == "__main__":
    asyncio.run(main())