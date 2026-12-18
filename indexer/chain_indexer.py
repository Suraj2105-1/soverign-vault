"""Blockchain log indexer.

Polls the configured JSON-RPC endpoint for events emitted by the Sovereign
Vault contracts, stores them in PostgreSQL (deduplicated by tx hash + log
index), and mirrors key state (DIDs, revocations) into the application tables.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Any, Optional

import requests
from Crypto.Hash import keccak

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from storage import repo
from storage.db import init_db

DEPLOYED_ADDRESSES_PATH = os.path.join(BASE_DIR, "deployed_addresses.json")


def _topic0(signature: str) -> str:
    k = keccak.new(digest_bits=256)
    k.update(signature.encode("ascii"))
    return "0x" + k.hexdigest()


EVENTS = {
    _topic0("DIDCreated(address,address,string)"): "DIDCreated",
    _topic0("DIDUpdated(address,address,string)"): "DIDUpdated",
    _topic0("DIDRevoked(address)"): "DIDRevoked",
    _topic0("StatusListCreated(bytes32,address,uint256)"): "StatusListCreated",
    _topic0("StatusUpdated(bytes32,uint256,bool)"): "StatusUpdated",
    _topic0("GroupRegistered(bytes32,address)"): "GroupRegistered",
    _topic0("GroupRevoked(bytes32)"): "GroupRevoked",
    _topic0("CredentialVerified(address,bytes32,uint8,uint256)"): "CredentialVerified",
    _topic0("VerifiersUpdated(address,address,address,address)"): "VerifiersUpdated",
}

ADDRESS_KEYS = (
    "didRegistry",
    "revocationRegistry",
    "thresholdSigner",
    "zkCredentialVerifierProxy",
)


def rpc_call(rpc_url: str, method: str, params: list) -> Any:
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    response = requests.post(rpc_url, json=payload, timeout=10)
    response.raise_for_status()
    body = response.json()
    if "error" in body:
        raise RuntimeError(f"RPC error: {body['error']}")
    return body.get("result")


def _addr(topic: str) -> str:
    return "0x" + topic[-40:].lower()


def _data_words(data_hex: str) -> list[bytes]:
    raw = bytes.fromhex(data_hex[2:] if data_hex.startswith("0x") else data_hex)
    return [raw[i:i + 32] for i in range(0, len(raw) - (len(raw) % 32), 32)]


def _decode_string(data_hex: str) -> str:
    raw = bytes.fromhex(data_hex[2:] if data_hex.startswith("0x") else data_hex)
    if len(raw) < 64:
        return ""
    offset = int.from_bytes(raw[0:32], "big")
    if offset + 32 > len(raw):
        return ""
    length = int.from_bytes(raw[offset:offset + 32], "big")
    start = offset + 32
    if start + length > len(raw):
        return ""
    return raw[start:start + length].decode("utf-8", errors="replace")


def _word_addr(word: bytes) -> str:
    return "0x" + word[-20:].hex()


def decode_event(name: str, topics: list[str], data_hex: str) -> Optional[dict]:
    topics = [t.lower() for t in topics]
    words = _data_words(data_hex or "0x")
    if name in ("DIDCreated", "DIDUpdated"):
        if len(topics) < 3:
            return None
        return {
            "did": _addr(topics[1]),
            "controller": _addr(topics[2]),
            "ipfsPointer": _decode_string(data_hex),
        }
    if name == "DIDRevoked":
        if len(topics) < 2:
            return None
        return {"did": _addr(topics[1])}
    if name == "StatusListCreated":
        if len(topics) < 3 or not words:
            return None
        return {
            "listId": topics[1],
            "owner": _addr(topics[2]),
            "length": int.from_bytes(words[0], "big"),
        }
    if name == "StatusUpdated":
        if len(topics) < 3 or not words:
            return None
        return {
            "listId": topics[1],
            "index": int(topics[2], 16),
            "status": bool(int.from_bytes(words[0], "big")),
        }
    if name == "GroupRegistered":
        if len(topics) < 3:
            return None
        return {"groupId": topics[1], "jointAddress": _addr(topics[2])}
    if name == "GroupRevoked":
        if len(topics) < 2:
            return None
        return {"groupId": topics[1]}
    if name == "CredentialVerified":
        if len(topics) < 3 or len(words) < 2:
            return None
        return {
            "holderDID": _addr(topics[1]),
            "credentialHash": topics[2],
            "proofType": int.from_bytes(words[0], "big"),
            "timestamp": int.from_bytes(words[1], "big"),
        }
    if name == "VerifiersUpdated":
        if len(words) < 4:
            return None
        return {
            "verifierAge": _word_addr(words[0]),
            "verifierIncome": _word_addr(words[1]),
            "verifierMembership": _word_addr(words[2]),
            "verifierCredit": _word_addr(words[3]),
        }
    return None


def apply_chain_event(name: str, payload: dict) -> None:
    """Mirror indexed chain state into application tables (idempotent)."""
    if name in ("DIDCreated", "DIDUpdated"):
        did = f"did:ethr:{payload['did'].lower()}"
        repo.record_did(did, payload["controller"].lower(), payload.get("ipfsPointer", ""))
    elif name == "DIDRevoked":
        repo.mark_did_revoked(f"did:ethr:{payload['did'].lower()}")
    elif name == "StatusUpdated" and payload.get("status") is True:
        repo.mark_revoked(payload["listId"].lower(), int(payload["index"]))


def load_contract_addresses(path: str = DEPLOYED_ADDRESSES_PATH) -> list[str]:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            addresses = json.load(f)
    except Exception:
        return []
    return [addresses[k] for k in ADDRESS_KEYS if addresses.get(k)]


def run_once(rpc_url: Optional[str] = None, max_blocks: int = 2000) -> int:
    rpc_url = rpc_url or os.environ.get("RPC_URL", "http://127.0.0.1:8545")
    latest_hex = rpc_call(rpc_url, "eth_blockNumber", [])
    latest = int(latest_hex, 16)
    cursor = repo.latest_indexed_block()
    if latest <= cursor:
        return 0
    from_block = cursor + 1
    to_block = min(latest, from_block + max_blocks - 1)
    addresses = load_contract_addresses()
    if not addresses:
        # Contracts are not deployed yet; retry from the same cursor later.
        return 0
    logs = rpc_call(rpc_url, "eth_getLogs", [{
        "fromBlock": hex(from_block),
        "toBlock": hex(to_block),
        "address": addresses,
    }]) or []
    processed = 0
    for log in logs:
        if not isinstance(log, dict):
            continue
        topics = log.get("topics") or []
        if not topics:
            continue
        name = EVENTS.get(str(topics[0]).lower())
        if name is None:
            continue
        payload = decode_event(name, topics, log.get("data", "0x"))
        if payload is None:
            continue
        try:
            tx_hash = log.get("transactionHash")
            log_index = int(log.get("logIndex", "0x0"), 16)
            block_number = int(log.get("blockNumber", "0x0"), 16)
            repo.record_chain_event(
                source="chain",
                event_type=name,
                tx_hash=tx_hash,
                log_index=log_index,
                block_number=block_number,
                payload=payload,
            )
            try:
                apply_chain_event(name, payload)
            except Exception as exc:
                print(f"[INDEXER] failed to apply {name}: {type(exc).__name__}: {exc}")
            processed += 1
        except Exception as exc:
            print(f"[INDEXER] failed to store {name}: {type(exc).__name__}: {exc}")
    repo.set_indexed_block(to_block)
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description="Sovereign Vault chain indexer")
    parser.add_argument(
        "--interval",
        type=float,
        default=float(os.environ.get("INDEXER_POLL_INTERVAL", "5")),
    )
    parser.add_argument("--once", action="store_true", help="run a single indexing cycle")
    args = parser.parse_args()

    init_db(create_tables=os.environ.get("DB_AUTO_CREATE", "1") == "1")
    print("[INDEXER] started")
    while True:
        try:
            processed = run_once()
            if processed:
                print(f"[INDEXER] indexed {processed} event(s)")
        except Exception as exc:
            print(f"[INDEXER] cycle failed: {type(exc).__name__}: {exc}")
        if args.once:
            break
        time.sleep(max(0.5, args.interval))


if __name__ == "__main__":
    main()
