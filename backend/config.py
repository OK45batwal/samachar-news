import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Samachar"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY") or os.getenv("SAMACHAR_JWT_SECRET") or ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    def model_post_init(self, __context):
        if not self.SECRET_KEY:
            if self.ENVIRONMENT.lower() == "production":
                raise ValueError("FATAL SECURITY ERROR: SECRET_KEY must be set via environment variable in production!")
            # Safe localized developer fallback for local test/dev suites
            self.SECRET_KEY = "samachar-dev-secret-key-local-only-never-use-in-production-789"
        elif self.ENVIRONMENT.lower() == "production" and "samachar-fact-intelligence" in self.SECRET_KEY:
            raise ValueError("FATAL SECURITY ERROR: Default example SECRET_KEY cannot be used in production!")

    DATABASE_URL: str = os.getenv("DATABASE_URL") or os.getenv("SAMACHAR_DATABASE_URL") or "sqlite+aiosqlite:///./samachar.db"
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    RATE_LIMIT_PER_MINUTE: int = 120

    CORS_ORIGINS: str = "*"
    API_DOMAIN: str = os.getenv("API_DOMAIN", "http://localhost:8000")
    SITE_URL: str = os.getenv("SITE_URL", "https://samachar-news.antideploy.app").rstrip("/")
    SENTRY_DSN: str = ""
    PROMETHEUS_ENABLED: bool = False

    FEED_INGESTION_INTERVAL_MINUTES: int = 30
    MAX_ARTICLES_PER_FEED: int = 25

    # Email / SMTP Configuration
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "no-reply@samachar.news")
    SMTP_FROM_NAME: str = "Samachar Truth Intelligence"

    @property
    def cors_origins_list(self) -> List[str]:
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
