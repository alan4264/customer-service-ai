import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# Set DATABASE_URL to override (Docker Compose stores it in the data volume);
# by default, a SQLite file in the directory the server is started from
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./customer_service.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
