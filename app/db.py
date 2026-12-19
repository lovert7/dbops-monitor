import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dbops.db")

# Pool sizing: pool_size + max_overflow should be >= the number of concurrent
# requests you expect (API workers x threads) and stay below the database's
# max_connections. Override from the environment per deployment.
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "5"))
MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "5"))
POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "30"))


class Base(DeclarativeBase):
    pass


_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    _kwargs["connect_args"] = {"check_same_thread": False}
if ":memory:" not in DATABASE_URL:
    _kwargs.update(
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_timeout=POOL_TIMEOUT,
        pool_recycle=1800,
    )

engine = create_engine(DATABASE_URL, **_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def pool_status() -> dict:
    p = engine.pool
    try:
        return {
            "size": p.size(),
            "checked_out": p.checkedout(),
            "overflow": max(0, p.overflow()),
            "max_overflow": MAX_OVERFLOW,
        }
    except AttributeError:  # pool types without these methods
        return {"info": p.status()}
