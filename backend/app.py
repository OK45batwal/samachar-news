import asyncio
import html
import json
import logging
import os
import re
from contextlib import asynccontextmanager
from urllib.parse import urljoin

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .config import settings
from .database import async_session, get_db, init_db
from .models.models import Article, ArticleStatus

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("samachar.app")

if settings.SENTRY_DSN:
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.1)
    except ImportError:
        logger.warning("SENTRY_DSN is set but sentry-sdk is not installed")

from .routes.admin_routes import router as admin_router
from .routes.auth_routes import router as auth_router
from .routes.bookmarks import router as bookmarks_router
from .routes.fact_check import router as fact_check_router
from .routes.news import router as news_router
from .seed import seed_database
from .services.scheduler import background_ingestion_loop
from .websocket.ws import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    await seed_database()

    # Launch background ingestion scheduler
    scheduler_task = asyncio.create_task(background_ingestion_loop(settings.FEED_INGESTION_INTERVAL_MINUTES))

    yield

    # Shutdown
    scheduler_task.cancel()
    try:
        await scheduler_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title=f"{settings.APP_NAME} Truth Intelligence Platform",
    version=settings.APP_VERSION,
    description="Real-Time Fact-Checked News Intelligence Platform with Automated Claim Extraction & Corroboration Engine",
    lifespan=lifespan,
    redirect_slashes=False,
)

# Dynamic CORS configuration supporting local dev and production hosting
cors_origins = set(settings.cors_origins_list)
for env_origin in (os.getenv("APP_URL"), os.getenv("SITE_URL")):
    if env_origin:
        cors_origins.add(env_origin.rstrip("/"))
cors_origins.update([
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8000",
    "https://samachar-news.antideploy.app",
])
if "*" in cors_origins and settings.ENVIRONMENT.lower() != "production":
    allowed_origins = ["*"]
    origin_regex = None
else:
    cors_origins.discard("*")
    allowed_origins = list(cors_origins)
    origin_regex = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Security Headers Middleware
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self' https:; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com https://www.googletagmanager.com; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net https://unpkg.com; "
        "font-src 'self' https://fonts.gstatic.com data:; "
        "img-src 'self' https: data: blob:; "
        "connect-src 'self' ws: wss: https:; "
        "frame-ancestors 'none';"
    )
    if request.method == "GET" and response.status_code == 200:
        if request.url.path.startswith("/api/news"):
            response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=120"
        elif request.url.path == "/api/stats":
            response.headers["Cache-Control"] = "public, max-age=300"
    content_type = response.headers.get("content-type", "")
    if "text/html" in content_type.lower() and "cache-control" not in response.headers:
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# Include Routers
app.include_router(auth_router)
app.include_router(news_router)
app.include_router(fact_check_router)
app.include_router(bookmarks_router)
app.include_router(admin_router)
app.include_router(ws_router)


@app.get("/api/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    database = "ok"
    try:
        await db.execute(select(1))
    except Exception:
        database = "unavailable"
    return {
        "status": "healthy" if database == "ok" else "degraded",
        "database": database,
        "platform": "Samachar Fact Intelligence",
        "version": settings.APP_VERSION,
    }


@app.get("/api/stats")
async def get_stats_alias(db: AsyncSession = Depends(get_db)):
    from .routes.news import get_platform_stats
    return await get_platform_stats(db)


def _absolute_url(path: str | None) -> str:
    if not path:
        return f"{settings.SITE_URL}/assets/icons/favicon.svg"
    if path.startswith(("http://", "https://")):
        return path
    return urljoin(f"{settings.SITE_URL}/", path.lstrip("/"))


_HEAD_META_RE = re.compile(
    r"\s*<title>.*?</title>"
    r'|\s*<meta name="description"[^>]*>'
    r'|\s*<link rel="canonical"[^>]*>'
    r'|\s*<meta (?:property|name)="(?:og|twitter):[^"]*"[^>]*>',
    re.IGNORECASE | re.DOTALL,
)


def _render_article_shell(shell: str, seo: str) -> str:
    """Swap the shell's generic head metadata for the story's own tags."""
    shell = _HEAD_META_RE.sub("", shell)
    if "<!-- ARTICLE_SEO -->" in shell:
        return shell.replace("<!-- ARTICLE_SEO -->", seo, 1)
    return shell.replace("</head>", f"{seo}\n</head>", 1)


@app.get("/article/{article_id}", include_in_schema=False)
@app.get("/article/{article_id}/{slug}", include_in_schema=False)
async def article_seo_page(article_id: str, slug: str = ""):
    """Serve the article shell with crawlable per-story metadata."""
    article_file = os.path.join(frontend_dir, "article.html")
    if not os.path.exists(article_file):
        return JSONResponse({"detail": "Article page unavailable"}, status_code=404)

    with open(article_file, encoding="utf-8") as f:
        shell = f.read()
    article = None
    if article_id.isdigit():
        parsed_id = int(article_id)
        if 1 <= parsed_id <= 2147483647:
            async with async_session() as db:
                result = await db.execute(
                    select(Article)
                    .options(selectinload(Article.category), selectinload(Article.source))
                    .where(Article.id == parsed_id)
                )
                article = result.scalar_one_or_none()

    if article is None or article.status != ArticleStatus.PUBLISHED:
        seo = (
            '<title>Article not found — Samachar</title>\n'
            '<meta name="robots" content="noindex" />\n'
            f'<link rel="canonical" id="canonicalLink" href="{settings.SITE_URL}/article/{html.escape(article_id)}" />'
        )
        return HTMLResponse(_render_article_shell(shell, seo), status_code=404)

    title = article.title or "Samachar"
    description = (article.summary or article.content or title).strip()
    description = " ".join(description.split())[:300]
    canonical = f"{settings.SITE_URL}/article/{article.id}"
    image = _absolute_url(article.image_url)
    source_name = article.source.name if article.source else "Wire"
    published = article.published_at.isoformat() if article.published_at else None

    json_ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": title,
        "description": description,
        "datePublished": published,
        "dateModified": article.updated_at.isoformat() if getattr(article, "updated_at", None) else published,
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "image": [image],
        "author": {"@type": "Organization", "name": source_name},
        "publisher": {
            "@type": "NewsMediaOrganization",
            "name": "Samachar News Intelligence",
            "logo": {"@type": "ImageObject", "url": f"{settings.SITE_URL}/assets/icons/favicon.svg"},
        },
        "articleSection": article.category.name if article.category else None,
    }
    json_ld = {k: v for k, v in json_ld.items() if v is not None}

    seo = "\n".join([
        f"<title>{html.escape(title)} — Samachar</title>",
        f'<meta name="description" content="{html.escape(description)}" />',
        f'<link rel="canonical" id="canonicalLink" href="{canonical}" />',
        '<meta property="og:type" content="article" />',
        f'<meta property="og:title" content="{html.escape(title)}" />',
        f'<meta property="og:description" content="{html.escape(description)}" />',
        f'<meta property="og:url" content="{canonical}" />',
        f'<meta property="og:image" content="{html.escape(image)}" />',
        '<meta name="twitter:card" content="summary_large_image" />',
        f'<meta name="twitter:title" content="{html.escape(title)}" />',
        f'<meta name="twitter:description" content="{html.escape(description)}" />',
        f'<meta name="twitter:image" content="{html.escape(image)}" />',
        f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>',
    ])
    return HTMLResponse(_render_article_shell(shell, seo))


frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    assets_dir = os.path.join(frontend_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    html_pages = [
        "home.html", "index.html", "latest.html", "trending.html",
        "article.html", "factcheck.html", "bookmarks.html", "profile.html",
        "login.html", "register.html", "about.html", "privacy.html", "terms.html", "404.html"
    ]
    for page_name in html_pages:
        page_file = os.path.join(frontend_dir, page_name)
        if os.path.exists(page_file):
            def create_page_handler(p):
                async def _page_handler():
                    return FileResponse(p)
                return _page_handler
            app.add_api_route(f"/{page_name}", create_page_handler(page_file), methods=["GET"], include_in_schema=False)

    root_static_files = {
        "sw.js": "application/javascript",
        "manifest.json": "application/manifest+json",
        "robots.txt": "text/plain",
        "sitemap.xml": "application/xml",
        "sitemap-news.xml": "application/xml",
        "rss.xml": "application/rss+xml",
    }
    for static_name, media_type in root_static_files.items():
        static_file = os.path.join(frontend_dir, static_name)
        if os.path.exists(static_file):
            def create_static_handler(p, mt):
                async def _static_handler():
                    return FileResponse(p, media_type=mt)
                return _static_handler
            app.add_api_route(
                f"/{static_name}",
                create_static_handler(static_file, media_type),
                methods=["GET"],
                include_in_schema=False,
            )


@app.get("/newsroom", include_in_schema=False)
async def newsroom_redirect():
    return RedirectResponse(url="/home.html", status_code=302)


@app.get("/")
async def api_root(request: Request):
    accept = request.headers.get("accept", "").lower()
    index_file = os.path.join(frontend_dir, "index.html")
    wants_json_only = "application/json" in accept and "text/html" not in accept
    if os.path.exists(index_file) and not wants_json_only:
        return FileResponse(index_file)

    return {
        "status": "online",
        "service": "Samachar Real-Time Fact Intelligence API",
        "version": settings.APP_VERSION,
        "docs_url": "/docs",
        "frontend_url": "http://localhost:5173",
    }
