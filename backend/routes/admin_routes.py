import hmac
import os
from typing import Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.auth import get_current_user, require_admin
from ..database import get_db
from ..models.models import Article, Category, Source, User
from ..services.news_service import ingest_all_feeds

router = APIRouter(prefix="/api/admin", tags=["admin"])


_require_admin = require_admin


async def _require_admin_or_cron_secret(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Allow Antideploy Cron via CRON_SECRET header or an authenticated admin user."""
    cron_secret = os.getenv("CRON_SECRET", "").strip()
    if cron_secret:
        auth_header = request.headers.get("authorization", "")
        bearer_secret = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
        header_secret = request.headers.get("x-cron-secret", "").strip()
        provided = header_secret or bearer_secret
        if provided and hmac.compare_digest(provided, cron_secret):
            return None

    auth_header = request.headers.get("authorization", "")
    token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else None
    user = await get_current_user(request=request, token=token, db=db)
    return await require_admin(user)


@router.get("/overview")
async def get_admin_overview(
    user: User = Depends(_require_admin),
    db: AsyncSession = Depends(get_db),
):
    users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    articles = (await db.execute(select(func.count(Article.id)))).scalar() or 0
    sources = (await db.execute(select(func.count(Source.id)))).scalar() or 0
    categories = (await db.execute(select(func.count(Category.id)))).scalar() or 0

    return {
        "users": users,
        "articles": articles,
        "sources": sources,
        "categories": categories,
    }


@router.post("/trigger-ingestion")
async def trigger_ingestion(user: Optional[User] = Depends(_require_admin_or_cron_secret)):
    result = await ingest_all_feeds()
    return {"message": "Ingestion triggered and completed", "result": result}
