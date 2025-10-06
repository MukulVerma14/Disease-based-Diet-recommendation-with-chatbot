from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

DB_FILENAME = os.environ.get("DIET_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "diet.db"))
DB_URL = f"sqlite:///{os.path.abspath(DB_FILENAME)}"

# For SQLite, check_same_thread=False is needed for FastAPI's threaded workers
engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_sqlite_automigrations():
    """Best-effort auto-migration for SQLite to add new columns if missing."""
    import sqlite3
    from sqlalchemy import text

    if not DB_URL.startswith("sqlite"):
        return

    # Ensure DB file exists
    os.makedirs(os.path.dirname(os.path.abspath(DB_FILENAME)), exist_ok=True)

    with engine.connect() as conn:
        # Users: preferences JSON
        try:
            conn.execute(text("SELECT preferences FROM users LIMIT 1"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferences JSON"))
            except Exception:
                pass

        # Reports: on_target as integer (0/1)
        try:
            conn.execute(text("SELECT on_target FROM reports LIMIT 1"))
        except Exception:
            try:
                conn.execute(text("ALTER TABLE reports ADD COLUMN on_target INTEGER"))
            except Exception:
                pass

        conn.commit()

