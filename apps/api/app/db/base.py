"""
SQLAlchemy async engine, session factory, and declarative base.
Uses SQLite + aiosqlite — zero setup, works out of the box.
"""
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from app.core.config import settings

# SQLite needs StaticPool + check_same_thread=False for async use
_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    # SQLite-specific settings
    **(
        {
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        }
        if _is_sqlite
        else {
            "pool_size": 10,
            "max_overflow": 20,
        }
    ),
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


async def get_db() -> AsyncSession:
    """FastAPI dependency — yields a session, commits on success, rolls back on error."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_tables() -> None:
    """Create all tables on startup (dev-friendly, no migration needed)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
