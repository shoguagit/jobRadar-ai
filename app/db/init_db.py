import asyncio
from app.db.database import engine, Base
from app.db import models  # noqa: F401 — importar para que SQLAlchemy registre los modelos


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tablas creadas correctamente")


if __name__ == "__main__":
    asyncio.run(init_db())