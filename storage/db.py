"""SQLAlchemy engine, session factory and ORM models.

Primary target is PostgreSQL. When DATABASE_URL is not set (plain local dev),
a SQLite file under ./data is used so the demo still runs without Docker.
The Docker Compose stack always sets DATABASE_URL=postgresql+psycopg://...
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def resolve_database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        data_dir = os.path.join(BASE_DIR, "data")
        os.makedirs(data_dir, exist_ok=True)
        return "sqlite:///" + os.path.join(data_dir, "sovereign_vault.sqlite3").replace("\\", "/")
    # Accept libpq-style URLs and normalise to the psycopg3 SQLAlchemy dialect.
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


DATABASE_URL = resolve_database_url()
DB_BACKEND = "postgresql" if DATABASE_URL.startswith("postgresql") else "sqlite"

_engine_kwargs: dict = {"pool_pre_ping": True, "future": True}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True, class_=Session)


class Base(DeclarativeBase):
    pass


class DIDRecord(Base):
    __tablename__ = "dids"

    did: Mapped[str] = mapped_column(String(128), primary_key=True)
    controller: Mapped[str] = mapped_column(String(64), nullable=False)
    ipfs_pointer: Mapped[str] = mapped_column(String(128), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class RevocationAllocation(Base):
    __tablename__ = "revocation_allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status_list_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    status_index: Mapped[int] = mapped_column(Integer, nullable=False)
    credential_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("status_list_id", "status_index", name="uq_revocation_allocation_slot"),
    )


class CredentialRecord(Base):
    __tablename__ = "credentials"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    issuer_did: Mapped[str] = mapped_column(String(128), nullable=False)
    holder_did: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    portal_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    credential_hash: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    status_list_id: Mapped[str] = mapped_column(String(80), nullable=False)
    status_index: Mapped[int] = mapped_column(Integer, nullable=False)
    issued_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        UniqueConstraint("status_list_id", "status_index", name="uq_credential_status_slot"),
    )


class VerificationRecord(Base):
    __tablename__ = "verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    proof_type: Mapped[int] = mapped_column(Integer, nullable=False)
    holder_did: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    credential_hash: Mapped[str] = mapped_column(String(80), nullable=False)
    nonce: Mapped[str] = mapped_column(String(66), nullable=False, unique=True)
    tx_hash: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    block_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    gas_used: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ChainEvent(Base):
    __tablename__ = "chain_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="chain")
    event_type: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    tx_hash: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    log_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    block_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="verification")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = ()


class IndexerCursor(Base):
    __tablename__ = "indexer_cursors"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    block_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class EncryptedState(Base):
    __tablename__ = "encrypted_state"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    blob: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db(create_tables: bool = True) -> None:
    if create_tables:
        Base.metadata.create_all(bind=engine)


def database_health() -> str:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return DB_BACKEND
    except Exception:
        return f"{DB_BACKEND}:unavailable"
