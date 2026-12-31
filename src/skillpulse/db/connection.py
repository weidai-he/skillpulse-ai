import sqlite3

from sqlalchemy import Engine, create_engine, event

from skillpulse.core.config import load_settings


def connect(url: str | None = None) -> Engine:
    if url is None:
        url = load_settings().database_url.get_secret_value()
    if url.startswith("sqlite:"):
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def enforce_keys(db: sqlite3.Connection, record: object) -> None:
            db.execute("PRAGMA foreign_keys=ON")

        return engine
    return create_engine(
        url, pool_pre_ping=True, pool_timeout=5, connect_args={"connect_timeout": 5}
    )
