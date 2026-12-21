"""Async PostgreSQL connections and request boundaries."""
import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

load_dotenv()
engine = create_async_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
Session = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Metadata shared by all application tables."""


async def session():
    """Rollback unfinished transactions on request exit."""
    async with Session() as db:
        yield db
