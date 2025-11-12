from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import getSettings
import os


settings = getSettings()


def buildDatabaseUrl() -> str:
    """Build a DB URL. If none is provided, use a local SQLite file.

    SQLite keeps this project simple to run without extra services.
    """
    if settings.databaseUrl:
        return settings.databaseUrl
    sqlitePath = os.path.join(os.path.dirname(__file__), "..", "app.db")
    sqlitePath = os.path.abspath(sqlitePath)
    return f"sqlite+pysqlite:///{sqlitePath}"


databaseUrl = buildDatabaseUrl()

engine = create_engine(databaseUrl, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def getDb():
    """Yield a database session and make sure it gets closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


