"""Persistence & infrastructure adapters for Sovereign Vault.

Local development falls back to SQLite / in-memory / local files when external
service URLs are not configured. Docker Compose (and production) uses:
  - PostgreSQL      (main relational data)
  - Redis           (single-use proof sessions / nonces)
  - MinIO / S3      (DID documents + encrypted attachments)
  - HashiCorp Vault (application secrets)
  - RabbitMQ        (async verification records + chain indexing)
"""
