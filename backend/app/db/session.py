from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings

_database_url = settings.DATABASE_URL
_connect_args: dict = {}
_engine_kwargs: dict = {"pool_pre_ping": True}

if _database_url.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}
    if _database_url in ("sqlite://", "sqlite+pysqlite://", "sqlite:///:memory:"):
        _engine_kwargs["poolclass"] = StaticPool

engine = create_engine(_database_url, connect_args=_connect_args, **_engine_kwargs)

if _database_url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
