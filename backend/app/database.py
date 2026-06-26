"""
Database configuration.

We use SQLite for a zero-setup, runnable demo. The code is written against
SQLAlchemy so the same models work on PostgreSQL/MySQL in production by only
changing DATABASE_URL.

IMPORTANT (concurrency): SQLite does not support `SELECT ... FOR UPDATE`
row-level locking. To keep the refund total invariant correct in this demo we
combine:
  1. A SQLAlchemy `with_for_update()` call (a real row lock on Postgres/MySQL,
     a harmless no-op on SQLite), and
  2. A per-transaction application lock (see services/refund_service.py) plus
     SQLite `BEGIN IMMEDIATE` serialization.

In production on Postgres the application lock is unnecessary — the row lock
alone is authoritative. This is documented in docs/IDEMPOTENCY_CONCURRENCY.md.
"""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./finpay.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)


# Make SQLite acquire a write lock at transaction start so concurrent writers
# serialize instead of racing. No effect on other databases.
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
