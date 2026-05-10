import re
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.config import settings

# Normalise the URL to the asyncpg dialect regardless of what the env provides
_db_url = settings.database_url
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif _db_url.startswith("postgresql://") and "+asyncpg" not in _db_url:
    _db_url = _db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

# asyncpg does not accept sslmode as a URL param — pass SSL via connect_args instead
_ssl_required = "sslmode=require" in _db_url
_db_url = re.sub(r'\?sslmode=\w+', '', _db_url)

_connect_args = {"ssl": "require"} if _ssl_required else {}
_connect_args["prepared_statement_cache_size"] = 0
_connect_args["statement_cache_size"] = 0

engine = create_async_engine(
    _db_url,
    echo=settings.debug,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
