from collections.abc import Generator

from fastapi import HTTPException
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

engine = None
if settings.database_url:
    database_url = settings.database_url
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(database_url, pool_pre_ping=True)


def get_session() -> Generator[Session, None, None]:
    if engine is None:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")
    with Session(engine) as session:
        yield session


def create_tables() -> None:
    if engine is None:
        return
    SQLModel.metadata.create_all(engine)
