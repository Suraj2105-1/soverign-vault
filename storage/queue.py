"""RabbitMQ publisher for asynchronous verification records."""
from __future__ import annotations

import json
import os
import threading
from typing import Optional

DEFAULT_QUEUE = "sv_events"


class EventPublisher:
    backend = "disabled"

    def __init__(self) -> None:
        self.queue = os.environ.get("RABBITMQ_QUEUE", DEFAULT_QUEUE)
        self.url = os.environ.get("RABBITMQ_URL", "").strip()
        self.enabled = False
        self._lock = threading.Lock()
        self._connection = None
        self._channel = None
        self._params = None
        if not self.url:
            return
        strict = os.environ.get("STORAGE_STRICT", "0") == "1"
        try:
            self._connect()
            self.enabled = True
            self.backend = "rabbitmq"
        except Exception as exc:
            if strict:
                raise RuntimeError(f"RabbitMQ is required but unavailable: {type(exc).__name__}") from exc
            print(f"[RABBITMQ] unavailable ({type(exc).__name__}); async queue disabled.")

    def _connect(self) -> None:
        import pika

        params = pika.URLParameters(self.url)
        params.socket_timeout = 3
        params.connection_attempts = 2
        connection = pika.BlockingConnection(params)
        channel = connection.channel()
        channel.queue_declare(queue=self.queue, durable=True)
        self._params = params
        self._connection = connection
        self._channel = channel

    def publish(self, event: dict) -> bool:
        if not self.enabled:
            return False
        import pika

        with self._lock:
            try:
                if self._connection is None or self._connection.is_closed:
                    self._connect()
                body = json.dumps(event, default=str)
                self._channel.basic_publish(
                    exchange="",
                    routing_key=self.queue,
                    body=body,
                    properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
                )
                return True
            except Exception:
                try:
                    self._connect()
                    body = json.dumps(event, default=str)
                    self._channel.basic_publish(
                        exchange="",
                        routing_key=self.queue,
                        body=body,
                        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
                    )
                    return True
                except Exception:
                    return False

    def close(self) -> None:
        with self._lock:
            try:
                if self._connection is not None and not self._connection.is_closed:
                    self._connection.close()
            except Exception:
                pass
            self._connection = None
            self._channel = None


_publisher: Optional[EventPublisher] = None


def get_publisher() -> EventPublisher:
    global _publisher
    if _publisher is None:
        _publisher = EventPublisher()
    return _publisher


def queue_status() -> str:
    return get_publisher().backend if get_publisher().enabled else "disabled"
