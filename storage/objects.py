"""MinIO / S3-compatible object storage for DID documents and attachments."""
from __future__ import annotations

import json
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

_OBJECT_STORE = None
_OBJECT_STORE_INITIALIZED = False


def _bucket_for_namespace(namespace: str) -> str:
    if namespace == "attachments":
        return os.environ.get("S3_BUCKET_ATTACHMENTS", "sv-attachments")
    return os.environ.get("S3_BUCKET_DID_DOCS", "sv-did-docs")


class S3ObjectStore:
    backend = "minio"

    def __init__(self) -> None:
        import boto3
        from botocore.config import Config

        self.endpoint = os.environ.get("S3_ENDPOINT", "").strip()
        self.client = boto3.client(
            "s3",
            endpoint_url=self.endpoint,
            aws_access_key_id=os.environ.get("S3_ACCESS_KEY", ""),
            aws_secret_access_key=os.environ.get("S3_SECRET_KEY", ""),
            region_name=os.environ.get("S3_REGION", "us-east-1"),
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                retries={"max_attempts": 2, "mode": "standard"},
            ),
        )

    def ensure_buckets(self) -> None:
        from botocore.exceptions import ClientError

        names = {
            _bucket_for_namespace("did-docs"),
            _bucket_for_namespace("attachments"),
        }
        for name in names:
            try:
                self.client.head_bucket(Bucket=name)
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", ""))
                if code in ("404", "NoSuchBucket", "NotFound"):
                    self.client.create_bucket(Bucket=name)
                elif code in ("403", "Forbidden"):
                    raise RuntimeError(f"MinIO bucket {name} is not accessible with current credentials")
                else:
                    raise
        return None

    def put_json(self, bucket: str, key: str, data: dict) -> None:
        body = json.dumps(data, sort_keys=True).encode("utf-8")
        self.client.put_object(
            Bucket=bucket,
            Key=key,
            Body=body,
            ContentType="application/json",
        )

    def get_json(self, bucket: str, key: str) -> dict:
        from botocore.exceptions import ClientError

        try:
            response = self.client.get_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code in ("NoSuchKey", "404", "NotFound"):
                raise FileNotFoundError(f"Object s3://{bucket}/{key} not found") from exc
            raise
        raw = response["Body"].read()
        return json.loads(raw.decode("utf-8"))


def init_object_store():
    """Initialise the object store once. Returns backend status string."""
    global _OBJECT_STORE, _OBJECT_STORE_INITIALIZED
    if _OBJECT_STORE_INITIALIZED:
        return _OBJECT_STORE.backend if _OBJECT_STORE is not None else "local"
    _OBJECT_STORE_INITIALIZED = True
    endpoint = os.environ.get("S3_ENDPOINT", "").strip()
    if not endpoint:
        _OBJECT_STORE = None
        return "local"

    strict = os.environ.get("STORAGE_STRICT", "0") == "1"
    try:
        store = S3ObjectStore()
        store.ensure_buckets()
        _OBJECT_STORE = store
        return "minio"
    except Exception as exc:
        if strict:
            raise RuntimeError(f"MinIO/S3 is required but unavailable: {type(exc).__name__}") from exc
        logger.warning("MinIO unavailable (%s); falling back to local file storage", type(exc).__name__)
        _OBJECT_STORE = None
        return "local"


def get_object_store() -> Optional[S3ObjectStore]:
    if not _OBJECT_STORE_INITIALIZED:
        init_object_store()
    return _OBJECT_STORE


def object_store_status() -> str:
    if not _OBJECT_STORE_INITIALIZED:
        return "local"
    return _OBJECT_STORE.backend if _OBJECT_STORE is not None else "local"
