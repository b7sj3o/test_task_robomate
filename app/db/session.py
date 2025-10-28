from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.base import Base
from app.core.loggers import db_logger


engine = create_async_engine(settings.database_url, echo=settings.debug, future=True)
async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def create_db():
    async with engine.begin() as conn:
        db_logger.info("Creating database tables")
        await conn.run_sync(Base.metadata.create_all)
        db_logger.info("Database tables created")


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
