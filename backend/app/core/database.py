from typing import Generator

from app.core.config import get_settings

try:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

    settings = get_settings()

    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )

    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    class Base(DeclarativeBase):
        pass

    def get_db() -> Generator[Session, None, None]:
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

except ImportError:
    # Allows health checks and non-DB tests to import app before SQLAlchemy is installed
    engine = None
    SessionLocal = None
    Base = object  # type: ignore

    def get_db():  # type: ignore
        raise RuntimeError(
            "SQLAlchemy is not installed. Run `pip install -r requirements.txt`."
        )
