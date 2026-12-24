from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


# --------------------------------------------------
# Database Engine
# --------------------------------------------------

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_use_lifo=True,
)

print("=== DATABASE CONFIG ===")
print("DATABASE:", engine.url.render_as_string(hide_password=True))
# --------------------------------------------------
# Session Factory
# --------------------------------------------------

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


# --------------------------------------------------
# Declarative Base
# --------------------------------------------------

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass


# --------------------------------------------------
# Dependency
# --------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """
    Provide a database session for a request.

    The session is always closed after the request,
    including when an exception occurs.
    """

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# --------------------------------------------------
# Database Health Check
# --------------------------------------------------

def check_database_connection() -> bool:
    """
    Check whether the database is reachable.

    Returns:
        True if the database connection succeeds.

    Raises:
        SQLAlchemyError if the connection fails.
    """

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return True


# --------------------------------------------------
# Database Cleanup
# --------------------------------------------------

def close_database() -> None:
    """Release all connections in the connection pool."""

    engine.dispose()
