# JobRadar AI 🎯

Sistema multi-agente de búsqueda de empleo construido con FastAPI, LangGraph y Claude API.

## ¿Qué hace?

1. **Scraper Agent** — busca ofertas de trabajo en tiempo real via JSearch API
2. **Analyzer Agent** — usa Claude para puntuar cada oferta vs tu perfil (0.0–1.0)
3. **Notifier Agent** — genera un digest HTML personalizado y lo envía por email

## Stack

- **API**: FastAPI + Pydantic v2 + JWT auth
- **Agentes**: LangChain + LangGraph + Claude API (claude-sonnet-4-6)
- **Vector DB**: ChromaDB + sentence-transformers (embeddings locales)
- **DB**: SQLAlchemy async + SQLite → PostgreSQL ready
- **Scheduler**: APScheduler (pipeline automático cada 6h)
- **Infra**: Docker + docker-compose
- **Tests**: pytest + pytest-asyncio (25 tests)

## Arquitectura

Cliente → AI Gateway → FastAPI → Orchestrator (LangGraph)
↓
┌───────────┼───────────┐
Scraper Analyzer Notifier
↓ ↓ ↓
JSearch Claude API Resend
↓ ↓
ChromaDB SQLite


## Instalación

```bash
git clone https://github.com/shoguagit/jobRadar-ai
cd jobRadar-ai
uv sync
cp .env.example .env  # agregar tus API keys
uv run uvicorn app.main:app --reload --port 8000
```

## Docker

```bash
docker compose up
```

## Tests

```bash
uv run pytest tests/ -v
```

## Endpoints principales

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | /api/v1/auth/register | Registro de usuario |
| POST | /api/v1/auth/login | Login + JWT |
| POST | /api/v1/jobs/scrape | Disparar scraping |
| GET | /api/v1/jobs/ | Listar ofertas |
| POST | /api/v1/jobs/analyze | Analizar con Claude |
| GET | /api/v1/jobs/matches | Ver matches por score |
| GET | /api/v1/jobs/digest/preview | Preview del email |