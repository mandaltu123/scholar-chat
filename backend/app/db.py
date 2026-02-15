from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import get_settings

Base = declarative_base()


def get_engine():
    settings = get_settings()
    connect_args = {}
    if settings.products_db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_engine(
        settings.products_db_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
