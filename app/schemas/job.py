from pydantic import BaseModel
from datetime import datetime


class JobOfferResponse(BaseModel):
    """Oferta de trabajo serializada para la API."""
    id: int
    external_id: str
    title: str
    company: str | None
    location: str | None
    description: str | None
    salary_min: float | None
    salary_max: float | None
    url: str | None
    source: str | None
    scraped_at: datetime

    model_config = {"from_attributes": True}


class JobScoreResponse(BaseModel):
    """Resultado del análisis de una oferta para un usuario."""
    id: int
    score: float
    match_reasons: str | None
    notified: bool
    created_at: datetime
    job_offer: JobOfferResponse

    model_config = {"from_attributes": True}


class SearchJobsRequest(BaseModel):
    """Parámetros para buscar ofertas manualmente."""
    query: str
    location: str | None = None
    limit: int = 10