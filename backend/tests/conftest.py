import os
import sys
import tempfile
from pathlib import Path

# Must be set BEFORE the app is imported.
_tmp = tempfile.mkdtemp(prefix="museviax_test_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp}/test.db")  # set TEST via DATABASE_URL=postgresql+psycopg2://... to test on PostgreSQL
os.environ["SECRET_KEY"] = "test-secret-key-test-secret-key-1234"
os.environ["UPLOADS_DIR"] = f"{_tmp}/uploads"
os.environ["AI_DETECTOR"] = "none"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "database"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def db():
    with SessionLocal() as s:
        yield s


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    from app.routers import auth, stylist

    auth.limiter.hits.clear()
    stylist.analyze_limiter.hits.clear()
    yield
