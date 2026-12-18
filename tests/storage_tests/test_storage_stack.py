import os
import tempfile
import uuid
from datetime import datetime, timezone

TEST_DB_PATH = os.path.join(
    tempfile.gettempdir(), f"sv_storage_test_{uuid.uuid4().hex}.sqlite3"
)
os.environ["DATABASE_URL"] = "sqlite:///" + TEST_DB_PATH.replace("\\", "/")

import pytest

from did.ipfs_storage import IPFSStorage
from storage import repo
from storage.db import init_db
from storage.kv import MemoryProofSessionStore

init_db(create_tables=True)


def _vc(status_index: int, holder: str = "did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266"):
    return {
        "id": f"urn:uuid:{uuid.uuid4()}",
        "issuer": "did:ethr:0x1111111111111111111111111111111111111111",
        "issuanceDate": datetime.now(timezone.utc).isoformat(),
        "expirationDate": datetime.now(timezone.utc).isoformat(),
        "credentialSubject": {"id": holder, "age": 28},
        "credentialStatus": {
            "id": "0x" + "ab" * 32,
            "statusListIndex": status_index,
        },
    }


def test_revocation_allocation_release_and_revoke():
    list_id = "0x" + "ab" * 32
    assert repo.allocate_revocation_index(list_id, 5) == 5
    assert repo.is_revocation_allocated(list_id, 5)
    # Duplicate requested slot must conflict (atomic DB constraint).
    with pytest.raises(repo.RevocationError) as exc:
        repo.allocate_revocation_index(list_id, 5)
    assert exc.value.status_code == 409
    # Auto-allocation skips taken slots.
    assert repo.allocate_revocation_index(list_id, None) == 0
    assert repo.allocate_revocation_index(list_id, None) == 1
    # Releasing an unlinked reservation makes it available again.
    repo.release_revocation_allocation(list_id, 1)
    assert not repo.is_revocation_allocated(list_id, 1)
    assert repo.allocate_revocation_index(list_id, None) == 1
    # Recording a VC links the allocation, so it can no longer be released.
    vc = _vc(5)
    repo.record_credential(vc, "0x" + "cd" * 32, "gov")
    repo.release_revocation_allocation(list_id, 5)
    assert repo.is_revocation_allocated(list_id, 5)
    assert repo.mark_revoked(list_id, 5) is True
    assert repo.mark_revoked(list_id, 5) is True
    assert repo.mark_revoked(list_id, 999) is False
    recent = repo.recent_credentials()
    assert any(r["id"] == vc["id"] and r["revoked"] for r in recent)


def test_did_state_verification_audit_and_chain_events():
    did = "did:ethr:0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    repo.record_did(did, did.lower().split(":")[-1], "Qm" + "1" * 44)
    repo.mark_did_revoked(did)
    blob = {"v": 1, "nonce": "n", "tag": "t", "ciphertext": "c"}
    repo.save_state_blob("unit-test", blob)
    assert repo.load_state_blob("unit-test") == blob
    nonce = "0x" + "ef" * 32
    kwargs = dict(
        proof_type=0,
        holder_did=did,
        credential_hash="0x" + "12" * 32,
        nonce=nonce,
    )
    assert repo.record_verification(**kwargs, success=True, tx_hash="0xabc", gas_used="123") is True
    # Same nonce cannot be inserted twice (idempotent).
    assert repo.record_verification(**kwargs, success=True, tx_hash="0xdef") is False
    assert any(v["txHash"] == "0xabc" for v in repo.recent_verifications())
    repo.add_audit_log("hello audit", "test")
    assert "hello audit" in repo.recent_audit_logs()
    event = dict(
        source="chain",
        event_type="DIDCreated",
        tx_hash="0x" + "34" * 32,
        log_index=0,
        block_number=3,
        payload={"did": "0xaa"},
    )
    assert repo.record_chain_event(**event) is True
    assert repo.record_chain_event(**event) is False
    repo.set_indexed_block(3)
    assert repo.latest_indexed_block() == 3


def test_memory_proof_session_store_single_use():
    store = MemoryProofSessionStore()
    store.put("nonce-1", {"ok": True}, ttl=60)
    assert store.consume("nonce-1") == {"ok": True}
    assert store.consume("nonce-1") is None
    store.put("nonce-2", {"ok": True}, ttl=-1)
    assert store.consume("nonce-2") is None


def test_async_worker_handles_event_and_writes_audit_log():
    from worker.worker import handle_event

    handle_event({
        "type": "proof_verified",
        "holderDID": "did:ethr:0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
        "success": True,
        "txHash": "0x" + "56" * 32,
    })
    logs = repo.recent_audit_logs()
    assert any("Async worker processed proof verification (verified)" in line for line in logs)


def test_local_object_storage_roundtrip_and_cid_validation():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.pop("S3_ENDPOINT", None)
        from storage import objects

        objects._OBJECT_STORE = None
        objects._OBJECT_STORE_INITIALIZED = False
        store = IPFSStorage(cache_dir=tmp)
        doc = {"id": "did:ethr:0xabc", "service": ["x"]}
        cid = store.add(doc)
        assert cid.startswith("Qm") and len(cid) == 46
        assert store.cat(cid) == doc
        with pytest.raises(ValueError):
            store.cat("../escape")
