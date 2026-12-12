import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

APP_ENV = os.getenv("APP_ENV", "development")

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

    DATABASE_URL: str
    SECRET_KEY: str

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()