"""One-command database setup: creates the PostgreSQL database if missing, creates all tables,
and (optionally) loads clearly-labelled SAMPLE data.

    python database/setup_db.py              # create + sample data
    python database/setup_db.py --no-seed    # create only
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402


def main() -> int:
    from app.config import settings

    url = make_url(settings.database_url)
    print(f"Database: {url.render_as_string(hide_password=True)}")
    try:
        if url.get_backend_name() == "postgresql":
            admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
            with admin.connect() as c:
                exists = c.execute(text("SELECT 1 FROM pg_database WHERE datname=:n"), {"n": url.database}).first()
                if not exists:
                    c.execute(text(f'CREATE DATABASE "{url.database}"'))
                    print(f"Created database '{url.database}'.")
            admin.dispose()
        from app.db import Base, SessionLocal, engine
        from app import models  # noqa: F401

        Base.metadata.create_all(engine)
        print("Tables are ready.")
    except OperationalError as exc:
        print("\nCould not connect to PostgreSQL.\n"
              "  1. Is PostgreSQL installed and running?\n"
              "  2. Does DATABASE_URL in your .env contain the right user and password?\n"
              f"\nTechnical detail: {str(exc.orig).strip()}")
        return 1

    if "--no-seed" not in sys.argv and settings.seed_sample_data:
        from seed_sample_data import seed_sample

        with SessionLocal() as db:
            print(seed_sample(db))
    print("Database setup complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
