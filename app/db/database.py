from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


# Motor async — maneja el pool de conexiones
engine = create_async_engine(
    settings.database_url,
    echo=settings.app_debug,   # imprime SQL en consola cuando debug=True
    future=True,
)

# Factory de sesiones — cada request obtiene su propia sesión
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # evita lazy loading errors post-commit
)


# Base para todos los modelos
class Base(DeclarativeBase):
    pass


# Dependency de FastAPI — inyecta la sesión en cada endpoint
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()