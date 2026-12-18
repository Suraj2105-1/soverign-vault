"""Proof-session store: Redis with TTL + atomic single-use consume.

Falls back to an in-memory store (with TTL) when REDIS_URL is not configured,
so local development / tests still work without Docker.
"""
from __future__ import annotations

import json
import os
import threading
import time


class MemoryProofSessionStore:
    backend = "memory"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}

    def _prune(self, now: float) -> None:
        expired = [k for k, v in self._data.items() if v["expires"] <= now]
        for k in expired:
            self._data.pop(k, None)

    def put(self, nonce: str, payload: dict, ttl: int) -> None:
        now = time.time()
        with self._lock:
            self._prune(now)
            self._data[nonce] = {"payload": payload, "expires": now + ttl}

    def consume(self, nonce: str) -> dict | None:
        now = time.time()
        with self._lock:
            self._prune(now)
            item = self._data.pop(nonce, None)
        if item is None or item["expires"] <= now:
            return None
        return item["payload"]

    def ping(self) -> bool:
        return True


class RedisProofSessionStore:
    backend = "redis"
    KEY_PREFIX = "sv:proof:"

    def __init__(self, url: str) -> None:
        import redis

        self.client = redis.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=3,
            socket_timeout=3,
        )

    def put(self, nonce: str, payload: dict, ttl: int) -> None:
        self.client.set(self.KEY_PREFIX + nonce, json.dumps(payload), ex=ttl)

    def consume(self, nonce: str) -> dict | None:
        # GETDEL is atomic: a nonce can only ever be consumed once.
        raw = self.client.getdel(self.KEY_PREFIX + nonce)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def ping(self) -> bool:
        return bool(self.client.ping())


def create_proof_store():
    url = os.environ.get("REDIS_URL", "").strip()
    strict = os.environ.get("STORAGE_STRICT", "0") == "1"
    if not url:
        return MemoryProofSessionStore()
    try:
        store = RedisProofSessionStore(url)
        store.ping()
        return store
    except Exception as exc:
        if strict:
            raise RuntimeError(f"Redis is required but unavailable: {type(exc).__name__}") from exc
        print(f"[REDIS] unavailable ({type(exc).__name__}); using in-memory proof sessions.")
        return MemoryProofSessionStore()
