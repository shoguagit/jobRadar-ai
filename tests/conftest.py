import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.main import app
from app.db.database import Base, get_db
from app.core.config import settings


# DB de testing — separada de la de desarrollo
TEST_DATABASE_URL = "sqlite+aiosqlite:///./data/test.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db():
    """Reemplaza la DB real por la de test en todos los endpoints."""
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_db():
    """Crea las tablas en la DB de test antes de todos los tests."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session():
    """Sesión de DB limpia para cada test."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    """Cliente HTTP para testear los endpoints."""
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def registered_user(client):
    """Usuario registrado listo para usar en tests."""
    response = await client.post("/api/v1/auth/register", json={
        "email": "test@jobradar.ai",
        "password": "testPassword123",
        "full_name": "Test User",
        "job_title": "Data Engineer",
        "skills": "Python, GCP, BigQuery",
        "location_preference": "Santiago, Chile",
    })
    return response.json()


@pytest_asyncio.fixture
async def auth_headers(client, registered_user):
    """Headers con JWT token para endpoints protegidos."""
    response = await client.post("/api/v1/auth/login", json={
        "email": "test@jobradar.ai",
        "password": "testPassword123",
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}