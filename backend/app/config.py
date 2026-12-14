import os
import re
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

BASE_DIR = Path(__file__).resolve().parent.parent

APP_ENV = os.getenv("APP_ENV", "development")
if APP_ENV not in {"development", "local", "test", "production"}:
    raise RuntimeError("Unknown APP_ENV")

ENV_FILE = (
    BASE_DIR / ".env.test"
    if APP_ENV == "test"
    else BASE_DIR / ".env"
)

if APP_ENV == "test" and not ENV_FILE.is_file():
    raise RuntimeError("Test environment file is missing")


class Settings(BaseSettings):

    APP_NAME: str = "SmartCommerce"
    APP_VERSION: str = "1.0.0"

    REDIS_URL: SecretStr | None = None
    AUTH_RPM: int = Field(30, ge=1, le=1000)
    API_RPM: int = Field(240, ge=1, le=5000)
    POOL_SIZE: int = Field(3, ge=1, le=20)
    POOL_OVERFLOW: int = Field(2, ge=0, le=20)
    POOL_TIMEOUT: int = Field(10, ge=1, le=60)
    DATABASE_URL: str
    SECRET_KEY: str
    FRONTEND_ORIGIN: str | None = None

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    model_config = SettingsConfigDict(
        env_file=None if APP_ENV == "production" else ENV_FILE,
        hide_input_in_errors=True,
        env_file_encoding="utf-8",
        extra="ignore"
    )


DEMO_DATABASE = "smartcommerce_demo"


def validate_production(config: Settings):
    if not re.fullmatch(r"https://[a-z0-9][a-z0-9-]*\.vercel\.app", config.FRONTEND_ORIGIN or ""):
        raise RuntimeError("Set one exact HTTPS Vercel frontend origin")
    if (len(config.SECRET_KEY.strip()) < 32 or len(set(config.SECRET_KEY)) < 8
            or config.SECRET_KEY.startswith("REPLACE_") or config.ALGORITHM != "HS256"
            or not 1 <= config.ACCESS_TOKEN_EXPIRE_MINUTES <= 60):
        raise RuntimeError("Invalid production authentication configuration")
    try:
        db = make_url(config.DATABASE_URL)
    except (ArgumentError, ValueError):
        raise RuntimeError("Invalid production database configuration") from None
    if (db.drivername != "postgresql+psycopg" or db.database != DEMO_DATABASE
            or not (db.host or "").endswith(".neon.tech")
            or db.query.get("sslmode") != "verify-full"
            or db.query.get("sslrootcert") != "system"
            or set(db.query) - {"sslmode", "sslrootcert", "channel_binding"}):
        raise RuntimeError("Use the isolated Neon demo database with verified TLS")
    if config.REDIS_URL:
        url = config.REDIS_URL.get_secret_value()
        if not url.startswith("rediss://") or "?" in url:
            raise RuntimeError("Optional production Redis requires TLS without overrides")


settings = Settings()
if APP_ENV == "production":
    validate_production(settings)
