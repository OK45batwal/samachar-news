# 📰 Samachar — Autonomous Truth-First News Intelligence Network

[![Tests & Build](https://img.shields.io/badge/tests-25%20passed%20%7C%2015%20pages%20verified-00F59B?style=for-the-badge&logo=pytest&logoColor=black)](https://github.com/OK45batwal/samachar-news)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Antideploy](https://img.shields.io/badge/Antideploy-Live-00F59B?style=for-the-badge&logo=rocket&logoColor=black)](https://samachar-news.antideploy.app)
[![Vite](https://img.shields.io/badge/Vite-6.4+-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vitejs.dev)
[![Python 3.14](https://img.shields.io/badge/Python-3.14+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Security Hardened](https://img.shields.io/badge/Security-Audit%20Hardened-00F59B?style=for-the-badge&logo=shield&logoColor=black)](https://github.com/OK45batwal/samachar-news)

**Samachar** is an autonomous news intelligence network engineered to restore factual clarity to digital journalism. It continuously ingests and triangulates real-time dispatches from **25+ accredited international wire services** (Reuters, BBC, Associated Press, The Hindu, Nature Journal, TechCrunch, Bloomberg, Deutsche Welle), strips sensationalist hyperbole, decomposes complex articles into atomic verifiable claims, and computes transparent **0–100% Truth Scorecards**.

🌐 **Live Deployment**: **[https://samachar-news.antideploy.app](https://samachar-news.antideploy.app)**  
📦 **Repository Remote**: **[https://github.com/OK45batwal/samachar-news](https://github.com/OK45batwal/samachar-news)**

---

## 🌟 Key Highlights & Capabilities

### 1. ⚡ 24x7 Autonomous Multi-Wire Ingestion & Dataset
- **Continuous Wire Ingestion**: Autonomous hourly GitHub Action ([`.github/workflows/live_news_updater.yml`](.github/workflows/live_news_updater.yml)) and ingestion pipeline ([`scripts/cron_ingest.py`](scripts/cron_ingest.py)) scraping 25+ global wire endpoints directly into a structured real-world dataset ([`frontend/assets/data/news.json`](frontend/assets/data/news.json)).
- **Semantic Wire Triangulation**: Corroborates breaking stories across multiple independent newsrooms (e.g., verifying a tech breakthrough across Reuters, IEEE Spectrum, and Bloomberg).
- **Sensationalism & Clickbait Penalty Engine**: Detects emotional hyperbole and uncredited assertions, deducting up to 40% from the credibility index.
- **Atomic Claim Extraction**: Automatically parses key assertions, quotes, and primary evidence citations for every article.

### 2. 🛡️ Enterprise Security & Hardened Architecture
- **Environment-Enforced Secret Validation**: Strict Pydantic startup validator preventing production boot if `SECRET_KEY` is missing or uses insecure defaults (`ENVIRONMENT=production`).
- **Database-Backed Token Revocation**: Revoked JWT tokens persist across server restarts in the `revoked_tokens` database table with sub-millisecond in-memory cache lookups.
- **Persistent Database OTP Verification**: Registration OTPs are stored with strict expiration timestamps in `email_otps` and dispatched via the Antideploy Resend relay (`RESEND_API_KEY`) or SMTP fallback, with zero client-side OTP bypasses or API response leaks.
- **Production Auth Protection**: Strict separation between local developer simulation and production deployments, preventing client-side auth forgery.
- **SQL LIKE Wildcard Injection Defense**: Search inputs are sanitized via `_escape_like()` escaping `%`, `_`, and `\` before querying PostgreSQL/SQLite.
- **Bounded In-Memory Rate Limiter**: Sliding-window rate limiter (`backend/services/rate_limit.py`) prevents per-request database write amplification.
- **Military-Grade Security Headers**: Strict HSTS (`max-age=31536000`), `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, and `Permissions-Policy`.

### 3. 🎨 Minimalist Editorial Obsidian UI/UX
- **Editorial Aesthetic**: Inspired by high-credibility newsrooms (*Reuters*, *The Verge*, *Axios*, *The New York Times*). Deep obsidian `#0B0E14` and slate `#111622` surfaces with hairline borders (`rgba(255, 255, 255, 0.08)`).
- **Universal Masthead & Global Navigation**: 100% consistent across all 14 HTML pages with `SAMACHAR` branding, live keyboard shortcut (`⌘K`) search palette, and responsive channel pill bar.
- **Harmonized 4-Column Universal Footer**: Consistent navigation across News Desks, Fact-Checking Workbench, Legal policies, and accredited wire agency attribution.
- **Quiet News Cards with Direct Wire Outbound Links**: Standardized 16:9 imagery, subtle hover lifts, credibility badges, and direct `${source} ↗` primary reporting links.
- **High-Performance In-Memory Cache**: Client-side singleton cache with 3-minute TTL eliminates redundant ~500KB `news.json` fetches during page navigation.

---

## 🏛️ System Architecture

```mermaid
graph TB
    subgraph WireIngestion ["24x7 Wire Ingestion & AI Engine"]
        Cron["GitHub Actions Hourly Cron<br/>live_news_updater.yml"] --> IngestScript["scripts/cron_ingest.py"]
        IngestScript --> RSS["25+ Global RSS Wire Feeds<br/>(Reuters, AP, BBC, DW, etc.)"]
        RSS --> FactCheckEngine["MEKA Truth Engine<br/>backend/ai/fact_checker.py"]
        FactCheckEngine --> DatasetExport["frontend/assets/data/news.json<br/>(150+ Verified Stories)"]
    end

    subgraph Hosting ["Antideploy Full-Stack Container (samachar-news.antideploy.app)"]
        DatasetExport --> StaticAssets["Vite-Built Frontend (15 Pages)<br/>Same-Origin /assets, /rss.xml, /sitemap.xml"]
        FastAPI["FastAPI REST Services (:8000)<br/>backend/app.py"]
    end

    subgraph Client ["Client Browser Runtime"]
        StaticAssets --> BrowserApp["Samachar Web App (Vanilla JS + Modern CSS)"]
        BrowserApp --> MemCache["3-Min In-Memory Cache<br/>(fetchNewsData)"]
        BrowserApp --> LocalStore["Local Archive & Token Session"]
        BrowserApp --> SearchPalette["Instant ⌘K Command Palette"]
    end

    subgraph Backend ["FastAPI & Data Services"]
        FastAPI --> RateLimiter["In-Memory Sliding-Window Rate Limiter<br/>(backend/services/rate_limit.py)"]
        FastAPI --> AuthGuards["JWT Auth & Security Guards<br/>(backend/auth/auth.py)"]
        FastAPI --> EmailRelay["Antideploy Resend Relay / SMTP<br/>(backend/services/email_service.py)"]
        AuthGuards --> DB[("PostgreSQL via asyncpg / SQLite")]
        DB --- T1["articles (indexed)"]
        DB --- T2["revoked_tokens"]
        DB --- T3["email_otps"]
    end

    BrowserApp -->|"Same-Origin API & Auth"| FastAPI
```

---

## 🚀 Quickstart & Setup

### Prerequisites
- **Python 3.11+** (Python 3.14 fully supported)
- **Node.js 18+** & **npm**

### 1. Clone the Repository
```bash
git clone https://github.com/OK45batwal/samachar-news.git
cd samachar-news
```

### 2. Environment Configuration
Copy the template and adjust secrets:
```bash
cp .env.example .env
```

### 3. Backend Setup & Run (Port 8000)
```bash
# Create & activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Seed initial verified stories, sources, & admin users
python3 -m backend.seed

# Start FastAPI server
uvicorn backend.app:app --reload --port 8000
```
- **Backend API**: `http://localhost:8000/api`
- **Interactive OpenAPI Docs**: `http://localhost:8000/docs`
- **Alternative ReDoc**: `http://localhost:8000/redoc`

### 4. Frontend Setup & Run (Port 5173)
```bash
# Install frontend dependencies
npm install

# Start Vite development server
npm run dev
```
- **Public Landing Page**: `http://localhost:5173/index.html`
- **Live News Portal**: `http://localhost:5173/home.html`
- **Latest Dispatches**: `http://localhost:5173/latest.html`
- **Claim Verification Workbench**: `http://localhost:5173/factcheck.html`
- **Trending Stories**: `http://localhost:5173/trending.html`
- **Saved Bookmarks Archive**: `http://localhost:5173/bookmarks.html`
- **User Profile & Account Deletion**: `http://localhost:5173/profile.html`

---

## 🔑 Accounts & Administrator Bootstrap

There are no default credentials. Register a normal account through the app, or create an
administrator at startup by setting `ADMIN_EMAIL` and `ADMIN_PASSWORD` in the environment.
The administrator is only created when both values are provided (see `.env.example`).

---

## 🧪 Verification & Test Suite

Run the entire end-to-end verification pipeline (UI structure audit, 25 pytest backend unit/integration tests, and Vite production bundle):

```bash
npm test
```

### Individual Validation Commands
```bash
# 1. Run all 25 backend unit & integration tests
.venv/bin/pytest tests/ -v

# 2. Run UI/UX structure & link audit across all 15 HTML pages
npm run audit:ui

# 3. Test Vite production bundle compilation
npm run build
```

### Test Coverage Highlights
- `test_password_hashing`: Bcrypt password salt & verification.
- `test_jwt_create_and_decode`: Cryptographic token signing & claim validation.
- `test_logout_revokes_token`: Persistent database token revocation on logout.
- `test_sensationalism_clickbait_detection`: NLP penalty scoring for clickbait phrasing.
- `test_claim_extraction`: Regex & syntactic assertion extraction.
- `test_search_like_wildcard_escaping`: LIKE wildcard injection protection (`%` and `_`).
- `test_platform_stats_dynamic_countries`: Dynamic distinct country calculation.
- `ui_audit`: Structural audit verifying universal header, footer, and brand consistency across all 14 pages.

---

## 📡 Core API Surface

| Endpoint | Method | Description | Auth Required |
|---|---|---|---|
| `/api/news/` | `GET` | Paginated verified articles with category, search (`q`), source, and credibility filters | No |
| `/api/news/{id}` | `GET` | Fetch single article with key claims, corroboration, and view count increment | No |
| `/api/news/stats` | `GET` | Platform statistics (total stories, active sources, avg truth index, countries) | No |
| `/api/news/sync` | `POST` | Trigger live RSS multi-wire ingestion and NLP truth evaluation | **Admin Only** |
| `/api/fact-check/verify` | `POST` | Custom claim verification through NLP semantic truth engine | No |
| `/api/auth/register` | `POST` | Register reader account with encrypted credentials | No |
| `/api/auth/login` | `POST` | Authenticate and obtain JWT access & refresh bearer tokens | No |
| `/api/auth/logout` | `POST` | Invalidate cookie and persistently revoke JWT bearer token | **Yes** |
| `/api/auth/send-auth-otp` | `POST` | Dispatch 6-digit security OTP via email with DB expiration | No |
| `/api/auth/verify-auth-otp`| `POST` | Validate 6-digit registration security code | No |
| `/api/auth/account` | `DELETE` | Permanently delete account and all associated user data | **Yes** |
| `/api/bookmarks/` | `GET` | Fetch user's saved reading list | **Yes** |

---

## 📁 Repository Directory Structure

```
samachar-news/
├── backend/
│   ├── ai/               # MEKA 3.0 Fact-checking NLP & claim extractor
│   ├── auth/             # JWT tokens, persistent revocation & auth guards
│   ├── models/           # SQLAlchemy schemas (Article, User, RevokedToken, EmailOtp, Bookmark)
│   ├── routes/           # FastAPI router endpoints (auth, news, bookmarks, factcheck)
│   ├── services/         # Rate limiting, news aggregation, and SMTP email services
│   ├── app.py            # FastAPI ASGI application & CORS configuration
│   ├── config.py         # Pydantic settings & environment-enforced validation
│   └── seed.py           # Database seeder with benchmark stories
├── frontend/
│   ├── assets/
│   │   ├── css/          # Minimalist layout tokens (variables.css, layout.css, style.css)
│   │   ├── js/           # Unified API client (api.js), layout controller (layout.js)
│   │   ├── data/         # Ingested multi-wire news dataset (news.json)
│   │   └── icons/        # SVG brand assets & favicons
│   ├── index.html        # Public marketing landing page
│   ├── home.html         # Main news portal with category channels & lead spotlight
│   ├── latest.html       # Real-time multi-wire feeds
│   ├── factcheck.html    # Interactive claim verification workbench
│   ├── login.html        # Clean sign in with brute-force protection
│   ├── register.html     # Multi-factor OTP account registration
│   ├── bookmarks.html    # Saved research archive and reading list
│   ├── profile.html      # Reader preferences, telemetry, & permanent delete account
│   ├── article.html      # Editorial reading view with audio narrator & wire links
│   ├── trending.html     # High-velocity verified stories
│   ├── about.html        # Verification methodology & 4-stage truth pipeline
│   ├── privacy.html      # Privacy policy & data sovereignty guarantees
│   ├── terms.html        # Terms of service & verification disclaimers
│   └── 404.html          # Fallback error route
├── scripts/
│   ├── cron_ingest.py    # 24x7 multi-wire RSS ingester & dataset exporter
│   ├── set_site_url.py   # Rewrite absolute site URLs after a domain move
│   ├── rotate_admin.py   # Rotate an account password and invalidate sessions
│   ├── backup_db.py      # Consistent SQLite/Postgres backup
│   └── ui_audit.py       # Automated UI structure & navigation audit script
├── tests/                # Pytest unit and integration test suites
└── package.json          # Vite bundler, scripts, and test runner
```

---

## 🚢 Deployment Workflow (Antideploy)

This project is hosted as a unified full-stack container on **Antideploy** ([https://samachar-news.antideploy.app](https://samachar-news.antideploy.app)) using [`Dockerfile`](Dockerfile) and [`.antideploy.json`](.antideploy.json):

- **Database**: Managed PostgreSQL (`DATABASE_URL`, normalized to `postgresql+asyncpg://` in `backend/database/__init__.py`).
- **Transactional Email**: Antideploy Resend relay (`RESEND_API_KEY`, `RESEND_API_URL`, `EMAIL_FROM`) for 6-digit registration OTPs and password resets.
- **Secrets & Runtime**: `SECRET_KEY` and `APP_URL`/`SITE_URL` are injected automatically by Antideploy in production.
- **Scheduled Ingestion**: `POST /api/admin/trigger-ingestion` accepts `CRON_SECRET` (`X-Cron-Secret` or `Authorization: Bearer <secret>`) for Antideploy Cron jobs.

```bash
# Run full local verification before deploying
npm test
```

### Domain and URL configuration

`SITE_URL` is the single source of truth for absolute links in email, RSS and sitemaps. After a domain move, run:

```bash
SITE_URL=https://example.com python -m scripts.set_site_url
SITE_URL=https://example.com python -m scripts.cron_ingest   # regenerate sitemaps/RSS
```

Per-article pages are served at `/article/{id}` with server-rendered title, description, canonical, Open Graph and `NewsArticle` JSON-LD. The old `/article.html?id=` URLs still work.

### Credential rotation and backups

```bash
# Rotate a password and invalidate existing sessions
python -m scripts.rotate_admin --email admin@samachar.news --password 'new-secret'

# Consistent backup (SQLite online backup, or Postgres pg_dump / asyncpg fallback)
python -m scripts.backup_db
```

For Postgres, keep the host's automated backups enabled as the primary recovery path and store `python -m scripts.backup_db` output off-host.

### Operations, Cron & Observability

- **Scheduled DB Backup (`.github/workflows/db_backup.yml`)**:
  - Runs daily at `02:00 UTC` (`0 2 * * *`) and supports manual runs via `workflow_dispatch`.
  - Requires the `DATABASE_URL` GitHub Actions repository secret.
  - Runs `python -m scripts.backup_db` (SQLite online backup, or Postgres `pg_dump` using `PG*` environment variables with an `asyncpg` pure-Python fallback) and uploads `backups/` as a workflow artifact with **7-day retention**.
- **Antideploy Ingestion Cron (`POST /api/admin/trigger-ingestion`)**:
  - Set `CRON_SECRET` in Antideploy environment variables and schedule a Cron job targeting `POST https://samachar-news.antideploy.app/api/admin/trigger-ingestion`.
  - Authenticate requests using either `X-Cron-Secret: <CRON_SECRET>` or `Authorization: Bearer <CRON_SECRET>` (verified via constant-time `hmac.compare_digest` in `backend/routes/admin_routes.py`; admin bearer JWTs are also accepted):
    ```bash
    curl -X POST https://samachar-news.antideploy.app/api/admin/trigger-ingestion \
      -H "X-Cron-Secret: $CRON_SECRET"
    ```
- **Sentry Monitoring (`SENTRY_DSN`)**:
  - Set `SENTRY_DSN` in `.env` or Antideploy environment variables to enable error tracking and tracing (`sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.1)` in `backend/app.py`, powered by `sentry-sdk[fastapi]`). Leave `SENTRY_DSN` empty to disable.

---

## 📜 License

Distributed under the **MIT License**. Engineered for absolute factual clarity and reader trust.
