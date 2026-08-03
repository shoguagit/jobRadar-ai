from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from functools import lru_cache

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "JobRadar AI"
    app_env: str = "development"
    app_debug: bool = True
    app_port: int = 8000
    secret_key: str = Field(..., min_length=32)

    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    anthropic_api_key: str = Field(...)
    anthropic_model: str = "claude-sonnet-4-6"
    anthropic_max_tokens: int = 2048

    langchain_tracing_v2: bool = True
    langchain_api_key: str = ""
    langchain_project: str = "jobRadar-ai"

    database_url: str = "sqlite+aiosqlite:///./data/jobRadar.db"

    chroma_persist_path: str = "./data/chroma"
    chroma_collection_name: str = "job_offers"

    embedding_model: str = "all-MiniLM-L6-v2"
    # --- Jobs API ---
    jsearch_api_key: str = ""
    jsearch_api_host: str = "jsearch.p.rapidapi.com"

    # --- Email ---
    resend_api_key: str = ""
    email_from: str = "noreply@jobRadar.ai"
    email_from_name: str = "JobRadar AI"

    # --- Scheduler ---
    scheduler_interval_hours: int = 6
    scheduler_timezone: str = "America/Santiago"

    # --- Rate limiting ---
    rate_limit_requests_per_minute: int = 60

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()