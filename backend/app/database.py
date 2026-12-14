from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings, APP_ENV


database_url = make_url(settings.DATABASE_URL)


if APP_ENV == "test":

    if database_url.database != "smartcommerce_test":
        raise RuntimeError(
            "Unsafe test database configuration. "
            "Testing is allowed only on smartcommerce_test."
        )


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=settings.POOL_SIZE,
    max_overflow=settings.POOL_OVERFLOW,
    pool_timeout=settings.POOL_TIMEOUT,
    hide_parameters=True,
    pool_recycle=300
)


SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)


class Base(DeclarativeBase):
    pass


def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()