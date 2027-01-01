from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ArthaAI Investment Advisor"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-change-in-production-arthaai-secret-key"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database: PostgreSQL in production, SQLite local default
    DATABASE_URL: str = "sqlite:///./arthaai.db"

    # Redis cache (optional)
    REDIS_URL: str = ""

    # Market data provider selection
    STOCK_DATA_PROVIDER: str = "auto"

    # Optional broker API credentials (server-side only)
    UPSTOX_ACCESS_TOKEN: str = ""
    ZERODHA_API_KEY: str = ""
    ZERODHA_ACCESS_TOKEN: str = ""
    ANGELONE_API_KEY: str = ""
    ANGELONE_CLIENT_CODE: str = ""
    ANGELONE_ACCESS_TOKEN: str = ""

    # Mutual Fund API
    MFAPI_BASE_URL: str = "https://api.mfapi.in"

    # News APIs (optional — public RSS feeds & Yahoo per-stock news work without keys)
    NEWS_API_KEY: str = ""
    NEWSDATA_API_KEY: str = ""
    GNEWS_API_KEY: str = ""
    MARKETAUX_API_KEY: str = ""

    # OpenAI (optional)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # SMTP email notifications (optional)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    # Cache TTLs (seconds)
    QUOTE_CACHE_TTL: int = 180
    HISTORY_CACHE_TTL: int = 900
    MF_CACHE_TTL: int = 3600
    NEWS_CACHE_TTL: int = 600

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def smtp_configured(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_USER and self.SMTP_PASSWORD)

    @property
    def openai_configured(self) -> bool:
        return bool(self.OPENAI_API_KEY)

    @property
    def newsapi_configured(self) -> bool:
        return bool(self.NEWS_API_KEY)

    @property
    def newsdata_configured(self) -> bool:
        return bool(self.NEWSDATA_API_KEY)

    @property
    def gnews_configured(self) -> bool:
        return bool(self.GNEWS_API_KEY)

    @property
    def marketaux_configured(self) -> bool:
        return bool(self.MARKETAUX_API_KEY)


@lru_cache
def get_settings() -> Settings:
    return Settings()
