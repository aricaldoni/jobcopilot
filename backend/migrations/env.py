"""Alembic migration environment.

Uses a *synchronous* psycopg2 engine for migrations because Python 3.14's
async DNS resolver fails to resolve the Supabase direct-connection host on
this machine (getaddrinfo errno 11001).  The application runtime continues
to use asyncpg via app.database.
"""
import re
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

from app.config import settings
from app.database import Base

# Import all models so Alembic sees them in Base.metadata
from app.models.user import User  # noqa: F401
from app.models.base_cv import BaseCV  # noqa: F401
from app.models.application import Application  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_sync_url() -> str:
    """Return a psycopg2-compatible URL with sslmode kept as a query param.

    psycopg2 *does* accept sslmode in the URL, unlike asyncpg.
    We just ensure the dialect prefix is correct.
    """
    url = settings.database_url
    # Strip any existing dialect prefix and use psycopg2
    for prefix in ("postgresql+asyncpg://", "postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg2://" + url[len(prefix):]
            break
    return url


def run_migrations_offline() -> None:
    context.configure(
        url=_get_sync_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    cfg = config.get_section(config.config_ini_section, {})
    cfg["sqlalchemy.url"] = _get_sync_url()

    connectable = engine_from_config(
        cfg,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
