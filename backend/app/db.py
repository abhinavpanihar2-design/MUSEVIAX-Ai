from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

_url = make_url(settings.database_url)
_kwargs = {"pool_pre_ping": True}
if _url.get_backend_name() == "sqlite":
    _kwargs["connect_args"] = {"check_same_thread": False}
engine = create_engine(settings.database_url, **_kwargs)

if _url.get_backend_name() == "sqlite":  # used only by the automated tests

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
