"""RabbitMQ consumer for asynchronous audit/notification events.

The Flask API publishes verification, credential, revocation and DID events to
the durable `sv_events` queue. This worker consumes them and records a
persistent audit entry for each event, decoupling slow side effects from the
request path. If RabbitMQ is not configured, the worker exits cleanly.
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from storage import repo
from storage.db import init_db


def _audit_message(event: dict) -> str:
    event_type = str(event.get("type", "unknown"))
    if event_type == "proof_verified":
        outcome = "verified" if event.get("success") else "rejected"
        return (
            f"Async worker processed proof verification ({outcome}) for "
            f"holder {event.get('holderDID', '')} tx={event.get('txHash') or 'n/a'}"
        )
    if event_type == "credential_issued":
        return (
            f"Async worker processed credential issuance {event.get('credentialId', '')} "
            f"at revocation index {event.get('revocationIndex', '')}"
        )
    if event_type == "credential_revoked":
        return (
            f"Async worker processed credential revocation at index "
            f"{event.get('revocationIndex', '')}"
        )
    if event_type in ("did_created", "did_updated"):
        return f"Async worker processed DID event for {event.get('did', '')}"
    return f"Async worker processed event: {event_type}"


def handle_event(event: dict) -> None:
    if not isinstance(event, dict):
        return
    message = _audit_message(event)
    repo.add_audit_log(message, "worker")
    print(f"[WORKER] {message}")


def run(url: str, queue: str) -> None:
    import pika

    params = pika.URLParameters(url)
    params.heartbeat = 30
    params.socket_timeout = 10
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=queue, durable=True)
    channel.basic_qos(prefetch_count=10)

    def on_message(ch, method, _properties, body):
        try:
            event = json.loads(body.decode("utf-8"))
            handle_event(event)
        except Exception as exc:
            print(f"[WORKER] failed to handle message: {type(exc).__name__}: {exc}")
        finally:
            ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue, on_message_callback=on_message)
    print(f"[WORKER] consuming queue {queue}")
    channel.start_consuming()


def main() -> None:
    init_db(create_tables=os.environ.get("DB_AUTO_CREATE", "1") == "1")
    url = os.environ.get("RABBITMQ_URL", "").strip()
    queue = os.environ.get("RABBITMQ_QUEUE", "sv_events")
    if not url:
        print("[WORKER] RABBITMQ_URL not set; worker exiting (queue disabled).")
        return
    while True:
        try:
            run(url, queue)
        except KeyboardInterrupt:
            print("[WORKER] stopping")
            return
        except Exception as exc:
            print(f"[WORKER] connection error ({type(exc).__name__}: {exc}); retrying in 5s")
            time.sleep(5)


if __name__ == "__main__":
    main()
