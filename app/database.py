import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker

POSTGRES_HOST = os.getenv("POSTGRES_HOST")

if POSTGRES_HOST:
    DATABASE_URL = URL.create(
        "postgresql+psycopg2",
        username=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "dbpass123"),
        host=POSTGRES_HOST,
        port=5432,
        database=os.getenv("POSTGRES_DB", "eventsdb"),
    )
    engine = create_engine(DATABASE_URL)
else:
    DATABASE_URL = "sqlite:////app/data/events.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
