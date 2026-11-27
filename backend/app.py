import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .database import get_db, init_db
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
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com; "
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
async def health_check():
    return {"status": "healthy", "platform": "Samachar Fact Intelligence", "version": settings.APP_VERSION}


@app.get("/api/stats")
async def get_stats_alias(db: AsyncSession = Depends(get_db)):
    from .routes.news import get_platform_stats
    return await get_platform_stats(db)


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


@app.get("/")
async def api_root(request: Request):
    accept = request.headers.get("accept", "")
    index_file = os.path.join(frontend_dir, "index.html")
    if "text/html" in accept and os.path.exists(index_file):
        return FileResponse(index_file)

    return {
        "status": "online",
        "service": "Samachar Real-Time Fact Intelligence API",
        "version": settings.APP_VERSION,
        "docs_url": "/docs",
        "frontend_url": "http://localhost:5173",
    }
