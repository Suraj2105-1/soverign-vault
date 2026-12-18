"""Repository helpers for PostgreSQL/SQLite backed application data."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from storage.db import (
    AuditLog,
    ChainEvent,
    CredentialRecord,
    DIDRecord,
    EncryptedState,
    IndexerCursor,
    RevocationAllocation,
    SessionLocal,
    VerificationRecord,
    utcnow,
)

MAX_REVOCATION_INDEX = 1000


class RevocationError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _parse_dt(value: Any) -> Optional[datetime]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------------------
# DIDs
# ---------------------------------------------------------------------------
def record_did(did: str, controller: str, ipfs_pointer: str) -> None:
    with SessionLocal.begin() as session:
        row = session.get(DIDRecord, did)
        now = utcnow()
        if row is None:
            session.add(DIDRecord(
                did=did,
                controller=controller,
                ipfs_pointer=ipfs_pointer,
                revoked=False,
                created_at=now,
                updated_at=now,
            ))
        else:
            row.controller = controller
            row.ipfs_pointer = ipfs_pointer
            row.updated_at = now


def mark_did_revoked(did: str) -> None:
    with SessionLocal.begin() as session:
        row = session.get(DIDRecord, did)
        if row is not None:
            row.revoked = True
            row.updated_at = utcnow()


# ---------------------------------------------------------------------------
# Revocation index allocation / revocation
# ---------------------------------------------------------------------------
def allocate_revocation_index(status_list_id: str, requested_index: Optional[int]) -> int:
    """Atomically reserve a revocation slot for a credential.

    Raises RevocationError(409) if the requested/default slot is taken or full.
    """
    with SessionLocal.begin() as session:
        if session.bind is not None and session.bind.dialect.name == "postgresql":
            # Serialise allocations across API/worker processes.
            session.execute(text("SELECT pg_advisory_xact_lock(77441122)"))
        used = set(
            session.execute(
                select(RevocationAllocation.status_index).where(
                    RevocationAllocation.status_list_id == status_list_id
                )
            ).scalars().all()
        )
        if requested_index is not None:
            if requested_index in used:
                raise RevocationError(409, "revocationIndex already assigned to another credential")
            index = requested_index
        else:
            index = 0
            while index in used:
                index += 1
            if index >= MAX_REVOCATION_INDEX:
                raise RevocationError(409, "Revocation list is full")
        if not (0 <= index < MAX_REVOCATION_INDEX):
            raise RevocationError(400, "revocationIndex must be an integer in [0, 999]")
        session.add(RevocationAllocation(
            status_list_id=status_list_id,
            status_index=index,
            revoked=False,
            allocated_at=utcnow(),
        ))
        return index


def release_revocation_allocation(status_list_id: str, index: int) -> None:
    """Release a reservation when credential issuance fails before a VC was produced."""
    with SessionLocal.begin() as session:
        alloc = session.execute(
            select(RevocationAllocation).where(
                RevocationAllocation.status_list_id == status_list_id,
                RevocationAllocation.status_index == int(index),
                RevocationAllocation.credential_id.is_(None),
            )
        ).scalar_one_or_none()
        if alloc is not None:
            session.delete(alloc)


def is_revocation_allocated(status_list_id: str, index: int) -> bool:
    with SessionLocal() as session:
        row = session.execute(
            select(RevocationAllocation.id).where(
                RevocationAllocation.status_list_id == status_list_id,
                RevocationAllocation.status_index == index,
            )
        ).scalar_one_or_none()
        return row is not None


def mark_revoked(status_list_id: str, index: int) -> bool:
    """Mark an allocated slot as revoked. Returns False if it was never allocated."""
    with SessionLocal.begin() as session:
        alloc = session.execute(
            select(RevocationAllocation).where(
                RevocationAllocation.status_list_id == status_list_id,
                RevocationAllocation.status_index == index,
            )
        ).scalar_one_or_none()
        if alloc is None:
            return False
        now = utcnow()
        alloc.revoked = True
        alloc.revoked_at = now
        cred = session.execute(
            select(CredentialRecord).where(
                CredentialRecord.status_list_id == status_list_id,
                CredentialRecord.status_index == index,
            )
        ).scalar_one_or_none()
        if cred is not None:
            cred.revoked = True
            cred.revoked_at = now
        return True


def allocated_revocation_indices(status_list_id: str) -> list[int]:
    with SessionLocal() as session:
        return list(
            session.execute(
                select(RevocationAllocation.status_index)
                .where(RevocationAllocation.status_list_id == status_list_id)
                .order_by(RevocationAllocation.status_index)
            ).scalars().all()
        )


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------
def record_credential(
    vc: dict,
    credential_hash: str,
    portal_type: Optional[str] = None,
) -> None:
    """Persist non-sensitive credential metadata after issuance."""
    subject = vc.get("credentialSubject") or {}
    status = vc.get("credentialStatus") or {}
    status_list_id = str(status.get("id") or "")
    try:
        status_index = int(status.get("statusListIndex"))
    except (TypeError, ValueError):
        status_index = -1

    with SessionLocal.begin() as session:
        exists = session.get(CredentialRecord, str(vc.get("id")))
        if exists is None:
            session.add(CredentialRecord(
                id=str(vc.get("id")),
                issuer_did=str(vc.get("issuer") or ""),
                holder_did=str(subject.get("id") or ""),
                portal_type=str(portal_type) if portal_type else None,
                credential_hash=credential_hash,
                status_list_id=status_list_id,
                status_index=status_index,
                issued_at=_parse_dt(vc.get("issuanceDate")),
                expires_at=_parse_dt(vc.get("expirationDate")),
                revoked=False,
                created_at=utcnow(),
            ))
        if status_list_id and status_index >= 0:
            alloc = session.execute(
                select(RevocationAllocation).where(
                    RevocationAllocation.status_list_id == status_list_id,
                    RevocationAllocation.status_index == status_index,
                )
            ).scalar_one_or_none()
            if alloc is not None and alloc.credential_id is None:
                alloc.credential_id = str(vc.get("id"))


def recent_credentials(limit: int = 50) -> list[dict]:
    with SessionLocal() as session:
        rows = session.execute(
            select(CredentialRecord).order_by(CredentialRecord.created_at.desc()).limit(limit)
        ).scalars().all()
        return [
            {
                "id": r.id,
                "issuerDID": r.issuer_did,
                "holderDID": r.holder_did,
                "portalType": r.portal_type,
                "credentialHash": r.credential_hash,
                "statusListId": r.status_list_id,
                "statusIndex": r.status_index,
                "revoked": r.revoked,
                "issuedAt": r.issued_at.isoformat() if r.issued_at else None,
                "expiresAt": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in rows
        ]


# ---------------------------------------------------------------------------
# Encrypted DKG state
# ---------------------------------------------------------------------------
def save_state_blob(name: str, blob: dict) -> None:
    with SessionLocal.begin() as session:
        session.merge(EncryptedState(name=name, blob=blob, updated_at=utcnow()))


def load_state_blob(name: str) -> Optional[dict]:
    with SessionLocal() as session:
        row = session.get(EncryptedState, name)
        return dict(row.blob) if row is not None and isinstance(row.blob, dict) else None


# ---------------------------------------------------------------------------
# Verification records / audit log / chain events
# ---------------------------------------------------------------------------
def record_verification(
    *,
    record_id: Optional[str] = None,
    proof_type: int,
    holder_did: str,
    credential_hash: str,
    nonce: str,
    tx_hash: Optional[str] = None,
    block_number: Optional[int] = None,
    gas_used: Optional[str] = None,
    success: bool = True,
    error: Optional[str] = None,
) -> bool:
    """Insert a verification record (idempotent on nonce)."""
    try:
        with SessionLocal.begin() as session:
            session.add(VerificationRecord(
                id=record_id or str(uuid.uuid4()),
                proof_type=int(proof_type),
                holder_did=holder_did,
                credential_hash=credential_hash,
                nonce=nonce,
                tx_hash=tx_hash,
                block_number=int(block_number) if block_number not in (None, "") else None,
                gas_used=str(gas_used) if gas_used not in (None, "") else None,
                success=bool(success),
                error=error,
                created_at=utcnow(),
            ))
        return True
    except IntegrityError:
        return False


def recent_verifications(limit: int = 50) -> list[dict]:
    with SessionLocal() as session:
        rows = session.execute(
            select(VerificationRecord).order_by(VerificationRecord.created_at.desc()).limit(limit)
        ).scalars().all()
        return [
            {
                "id": r.id,
                "proofType": r.proof_type,
                "holderDID": r.holder_did,
                "txHash": r.tx_hash,
                "blockNumber": r.block_number,
                "gasUsed": r.gas_used,
                "success": r.success,
                "error": r.error,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]


def add_audit_log(message: str, category: str = "verification") -> None:
    with SessionLocal.begin() as session:
        session.add(AuditLog(category=category, message=message, created_at=utcnow()))


def recent_audit_logs(limit: int = 100) -> list[str]:
    with SessionLocal() as session:
        rows = session.execute(
            select(AuditLog.message).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
        ).scalars().all()
        return list(rows)


def record_chain_event(
    *,
    source: str,
    event_type: str,
    tx_hash: Optional[str],
    log_index: Optional[int],
    block_number: Optional[int],
    payload: dict,
) -> bool:
    """Insert an indexed event once (deduplicated when tx/log are present)."""
    with SessionLocal.begin() as session:
        if tx_hash is not None and log_index is not None:
            existing = session.execute(
                select(ChainEvent.id).where(
                    ChainEvent.tx_hash == tx_hash,
                    ChainEvent.log_index == log_index,
                    ChainEvent.event_type == event_type,
                )
            ).scalar_one_or_none()
            if existing is not None:
                return False
        session.add(ChainEvent(
            source=source,
            event_type=event_type,
            tx_hash=tx_hash,
            log_index=log_index,
            block_number=int(block_number) if block_number not in (None, "") else None,
            payload=payload or {},
            created_at=utcnow(),
        ))
        return True


def latest_indexed_block() -> int:
    with SessionLocal() as session:
        cursor = session.get(IndexerCursor, "chain")
        if cursor is not None:
            return int(cursor.block_number)
        value = session.execute(
            select(func.max(ChainEvent.block_number)).where(ChainEvent.source == "chain")
        ).scalar_one_or_none()
        return int(value) if value is not None else 0


def set_indexed_block(block_number: int, name: str = "chain") -> None:
    with SessionLocal.begin() as session:
        cursor = session.get(IndexerCursor, name)
        if cursor is None:
            session.add(IndexerCursor(name=name, block_number=int(block_number), updated_at=utcnow()))
        else:
            cursor.block_number = int(block_number)
            cursor.updated_at = utcnow()
