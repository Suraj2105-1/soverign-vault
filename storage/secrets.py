"""Optional HashiCorp Vault secret loading (KV v2).

Enabled only when SECRETS_BACKEND=vault. When disabled (default local dev),
secrets are read from environment variables / .env as before.
"""
import os

SECRET_KEYS = (
    "API_AUTH_TOKEN",
    "STATE_ENCRYPTION_KEY",
    "SIGNER_KEY",
    "ATTACHMENT_ENCRYPTION_KEY",
)


def load_secrets_from_vault() -> dict:
    """Load application secrets from Vault into os.environ.

    Returns a small status dict safe to expose (never includes values).
    Raises RuntimeError if Vault is requested but cannot be read.
    """
    backend = os.environ.get("SECRETS_BACKEND", "env").strip().lower()
    if backend != "vault":
        return {"backend": "env", "loaded": []}

    addr = os.environ.get("VAULT_ADDR", "").strip()
    token = os.environ.get("VAULT_TOKEN", "").strip()
    if not addr or not token:
        raise RuntimeError("SECRETS_BACKEND=vault requires VAULT_ADDR and VAULT_TOKEN")

    try:
        import hvac
    except ImportError as exc:  # pragma: no cover - dependency is in requirements.txt
        raise RuntimeError("hvac package is required for Vault support") from exc

    client = hvac.Client(url=addr, token=token)
    if not client.is_authenticated():
        raise RuntimeError("Vault authentication failed")

    mount = os.environ.get("VAULT_MOUNT_POINT", "secret")
    path = os.environ.get("VAULT_SECRET_PATH", "sovereign-vault")
    try:
        response = client.secrets.kv.v2.read_secret_version(path=path, mount_point=mount)
        data = (response.get("data") or {}).get("data") or {}
    except Exception as exc:
        raise RuntimeError(f"Failed to read Vault secret {mount}/{path}: {type(exc).__name__}") from exc

    loaded = []
    for key in SECRET_KEYS:
        value = data.get(key)
        if isinstance(value, str) and value:
            os.environ[key] = value
            loaded.append(key)

    loaded_set = set(loaded)
    missing_required = [k for k in ("API_AUTH_TOKEN", "STATE_ENCRYPTION_KEY") if k not in loaded_set and not os.environ.get(k)]
    if missing_required:
        raise RuntimeError("Vault is missing required secrets: " + ", ".join(missing_required))

    return {"backend": "vault", "path": f"{mount}/{path}", "loaded": sorted(loaded)}
