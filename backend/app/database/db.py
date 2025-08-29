from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

# ------------------------
# Load environment variables
# ------------------------
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is not set!")

# ------------------------
# Engine & Session
# ------------------------
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # helps avoid stale connections
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ------------------------
# Import Base (for Alembic)
# ------------------------
from app.database.models import Base  # ✅ Single source of truth for metadata

# ------------------------
# Dependency for FastAPI
# ------------------------
def get_db():
    """
    Yield a new database session per request and ensure it is closed properly.
    Usage in FastAPI routes:
        db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
