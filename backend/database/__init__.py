from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from ..config import settings


def _normalize_database_url(raw_url: str) -> tuple[str, dict]:
    """Normalize DATABASE_URL for async SQLAlchemy (SQLite or asyncpg Postgres)."""
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql://" + raw_url[len("postgres://"):]

    if raw_url.startswith("postgresql://"):
        raw_url = "postgresql+asyncpg://" + raw_url[len("postgresql://"):]

    if "sqlite" in raw_url:
        return raw_url, {"check_same_thread": False}

    connect_args: dict = {}
    if raw_url.startswith("postgresql+asyncpg://"):
        parsed = urlparse(raw_url)
        query = parse_qs(parsed.query, keep_blank_values=True)
        sslmode = query.pop("sslmode", [None])[0]
        query.pop("channel_binding", None)
        if sslmode and sslmode != "disable":
            connect_args["ssl"] = "require" if sslmode == "require" else sslmode
        new_query = urlencode(query, doseq=True)
        raw_url = urlunparse(parsed._replace(query=new_query))

    return raw_url, connect_args


_db_url, _connect_args = _normalize_database_url(settings.DATABASE_URL)

engine = create_async_engine(
    _db_url,
    echo=False,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Safe schema migration for added columns
        from sqlalchemy import text
        for stmt in (
            "ALTER TABLE email_otps ADD COLUMN attempts INTEGER DEFAULT 0",
            "ALTER TABLE users ADD COLUMN token_version INTEGER DEFAULT 0",
        ):
            try:
                async with conn.begin_nested():
                    await conn.execute(text(stmt))
            except Exception:
                pass
