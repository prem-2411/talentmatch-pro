from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

_is_sqlite = settings.DATABASE_URL.startswith("sqlite")
_kwargs = {"connect_args": {"check_same_thread": False}} if _is_sqlite else {"pool_pre_ping": True, "pool_recycle": 1800}

engine = create_engine(settings.DATABASE_URL, **_kwargs)

if _is_sqlite:
    @event.listens_for(engine, "connect")
    def _sqlite_fk(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")
else:
    @event.listens_for(engine, "checkout")
    def _clear_audit_user(dbapi_conn, *_):
        # Triggers read @app_user_id to record who made a change; never let it leak between requests.
        cur = dbapi_conn.cursor()
        cur.execute("SET @app_user_id = NULL")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def is_mysql(db) -> bool:
    return db.get_bind().dialect.name in ("mysql", "mariadb")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
