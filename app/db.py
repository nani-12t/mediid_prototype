import os
from contextlib import contextmanager
from dotenv import load_dotenv

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()


class Base(DeclarativeBase):
    pass


def database_url():
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("DATABASE_URL must point to an independent PostgreSQL database")
    if not value.startswith("postgresql+psycopg://"):
        raise RuntimeError("Only PostgreSQL via psycopg is supported")
    return value


engine = create_engine(database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


@contextmanager
def transaction():
    with SessionLocal() as session:
        with session.begin():
            yield session
