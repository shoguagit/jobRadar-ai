from datetime import datetime, timezone
from sqlalchemy import String, Boolean, DateTime, Float, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Usuario del sistema — quien recibe las alertas de empleo."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)

    # Perfil de búsqueda (lo que el Analyzer Agent usa para scorear)
    job_title: Mapped[str] = mapped_column(String(255), nullable=True)
    skills: Mapped[str] = mapped_column(Text, nullable=True)       # JSON string: ["Python", "GCP"]
    min_salary: Mapped[float] = mapped_column(Float, nullable=True)
    location_preference: Mapped[str] = mapped_column(String(255), nullable=True)

    # Relaciones
    job_scores: Mapped[list["JobScore"]] = relationship(back_populates="user")


class JobOffer(Base):
    """Oferta de trabajo scrapeada."""
    __tablename__ = "job_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    salary_min: Mapped[float] = mapped_column(Float, nullable=True)
    salary_max: Mapped[float] = mapped_column(Float, nullable=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=True)
    source: Mapped[str] = mapped_column(String(100), nullable=True)   # "jsearch", "linkedin", etc
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False) # detectado por ChromaDB
    embedding_id: Mapped[str] = mapped_column(String(255), nullable=True) # ID en ChromaDB
    scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    # Relaciones
    scores: Mapped[list["JobScore"]] = relationship(back_populates="job_offer")


class JobScore(Base):
    """Score de match entre un usuario y una oferta — generado por Analyzer Agent."""
    __tablename__ = "job_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    job_offer_id: Mapped[int] = mapped_column(Integer, ForeignKey("job_offers.id"), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)         # 0.0 a 1.0
    match_reasons: Mapped[str] = mapped_column(Text, nullable=True)     # JSON: por qué matchea
    notified: Mapped[bool] = mapped_column(Boolean, default=False)      # si ya se envió por email
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    # Relaciones
    user: Mapped["User"] = relationship(back_populates="job_scores")
    job_offer: Mapped["JobOffer"] = relationship(back_populates="scores")


class ScraperLog(Base):
    """Log de cada ejecución del Scraper Agent — para debugging y métricas."""
    __tablename__ = "scraper_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    offers_found: Mapped[int] = mapped_column(Integer, default=0)
    offers_new: Mapped[int] = mapped_column(Integer, default=0)
    offers_duplicate: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(50), default="success")  # success / error
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)