"""Keep routine liveness probes independent of Neon compute and Redis."""

import logging
from functools import lru_cache

from alembic.script import ScriptDirectory
from sqlalchemy.exc import SQLAlchemyError

from app.config import APP_ENV, BASE_DIR, DEMO_DATABASE
from app.database import engine

log = logging.getLogger("smartcommerce")


@lru_cache(maxsize=1)
def expected_revision():
    return ScriptDirectory(str(BASE_DIR / "migrations")).get_current_head()


def database_ready():
    try:
        with engine.connect() as connection:
            row = connection.exec_driver_sql(
                "SELECT current_database(), version_num FROM alembic_version"
            ).one_or_none()
        if (
            row
            and row[1] == expected_revision()
            and (APP_ENV != "production" or row[0] == DEMO_DATABASE)
        ):
            return True
    except SQLAlchemyError:
        log.error('{"event":"database_unavailable"}')
        return False
    log.error('{"event":"schema_not_ready"}')
    return False
