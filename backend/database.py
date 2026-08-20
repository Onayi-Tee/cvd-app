from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from urllib.parse import urlparse, urlunparse
from .config import settings
from .models import Base
import logging

logger = logging.getLogger(__name__)


def ensure_database_exists(database_url: str):
    try:
        if database_url.startswith("mysql"):
            parsed = urlparse(database_url)
            database_name = parsed.path.lstrip('/')
            if not database_name:
                return
            server_url = urlunparse((parsed.scheme, parsed.netloc, '/', '', '', ''))
            engine = create_engine(server_url)
            with engine.connect() as connection:
                connection.execute(text(
                    f"CREATE DATABASE IF NOT EXISTS `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                ))
                connection.commit()
    except Exception as e:
        logger.warning(f"Could not initialize MySQL database: {e}. Falling back to SQLite.")
        return False
    return True

# Try to connect to configured database, fall back to SQLite if needed
database_url = settings.DATABASE_URL
db_available = True
if database_url.startswith("mysql"):
    if not ensure_database_exists(database_url):
        logger.warning("Using SQLite fallback instead of MySQL")
        database_url = "sqlite:///./cvd_app.db"
        db_available = False
elif database_url and "sqlite" not in database_url:
    db_available = True

# Create database engine
try:
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False} if "sqlite" in database_url else {}
    )
    # Test connection
    with engine.connect() as conn:
        logger.info(f"Connected to database: {database_url}")
except Exception as e:
    logger.warning(f"Could not connect to {database_url}: {e}. Using SQLite fallback.")
    database_url = "sqlite:///./cvd_app.db"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    db_available = False

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create all tables
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.warning(f"Could not create tables: {e}")

def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
