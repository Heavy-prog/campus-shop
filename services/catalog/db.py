"""Database start-up shared by the replicas of the service."""
import logging
import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

log = logging.getLogger(__name__)


def connect(url, metadata, seed=None, attempts=30, delay=2):
    """Create the tables once, waiting for the database to accept connections."""
    engine = create_engine(url, pool_pre_ping=True)
    for attempt in range(1, attempts + 1):
        try:
            with engine.begin() as conn:
                if engine.dialect.name == "postgresql":
                    # Replicas start together; only one may create the tables.
                    conn.execute(text("SELECT pg_advisory_xact_lock(418)"))
                metadata.create_all(conn)
                if seed:
                    seed(conn)
            return engine
        except OperationalError:
            if attempt == attempts:
                raise
            log.warning("database not ready, attempt %s", attempt)
            time.sleep(delay)
