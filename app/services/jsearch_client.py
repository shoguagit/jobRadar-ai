import httpx
import json
import base64
from app.core.config import settings
import structlog

logger = structlog.get_logger()

HEADERS = {
    "x-rapidapi-key": settings.jsearch_api_key,
    "x-rapidapi-host": settings.jsearch_api_host,
    "Content-Type": "application/json",
}


async def search_jobs(
    query: str,
    location: str = "Chile",
    num_pages: int = 1,
    date_posted: str = "week",
) -> list[dict]:
    params = {
        "query": f"{query} in {location}",
        "num_pages": str(num_pages),
        "date_posted": date_posted,
        "country": "CL",
    }

    url = "https://jsearch.p.rapidapi.com/search-v2"

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(url, headers=HEADERS, params=params)
            response.raise_for_status()
            data = response.json()

            # v2 devuelve data["data"]["jobs"] como lista de strings base64
            raw_jobs = data.get("data", {}).get("jobs", [])

            jobs = []
            for item in raw_jobs:
                if isinstance(item, dict):
                    jobs.append(item)
                elif isinstance(item, str):
                    # decodificar base64
                    try:
                        padding = 4 - len(item) % 4
                        padded = item + "=" * padding
                        decoded = base64.b64decode(padded).decode("utf-8")
                        job_dict = json.loads(decoded)
                        jobs.append(job_dict)
                    except Exception as decode_err:
                        logger.warning("jsearch_decode_error", error=str(decode_err))
                        continue

            logger.info("jsearch_results", query=query, count=len(jobs))
            if jobs:
                logger.info("jsearch_first_job_keys", keys=list(jobs[0].keys())[:10])
            return jobs

        except httpx.HTTPStatusError as e:
            logger.error("jsearch_http_error", status=e.response.status_code, detail=str(e))
            return []
        except Exception as e:
            logger.error("jsearch_error", error=str(e))
            return []


def parse_job(raw: dict) -> dict:
    return {
        "external_id": raw.get("job_id", ""),
        "title": raw.get("job_title", ""),
        "company": raw.get("employer_name", ""),
        "location": f"{raw.get('job_city', '')} {raw.get('job_country', '')}".strip(),
        "description": str(raw.get("job_description", ""))[:5000],
        "salary_min": raw.get("job_min_salary"),
        "salary_max": raw.get("job_max_salary"),
        "url": raw.get("job_apply_link", ""),
        "source": "jsearch",
    }