import os
import re
import json
import hashlib

from storage.objects import get_object_store

CID_RE = re.compile(r'^Qm[1-9A-HJ-NP-Za-km-z]{44,50}$')


class IPFSStorage:
    """Content-addressed metadata store.

    Uses MinIO/S3-compatible object storage when S3_ENDPOINT is configured
    (namespaces map to separate buckets: did-docs / attachments); otherwise
    falls back to the local .ipfs_mock directory for development.
    """
    def __init__(self, cache_dir: str = ".ipfs_mock", namespace: str = "did-docs"):
        self.cache_dir = os.path.realpath(cache_dir)
        self.namespace = namespace
        self._object_store = get_object_store()
        if self._object_store is None:
            os.makedirs(self.cache_dir, exist_ok=True)

    @property
    def backend(self) -> str:
        return self._object_store.backend if self._object_store is not None else "local"

    @staticmethod
    def _b58encode(data: bytes) -> str:
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        num = int.from_bytes(data, 'big')
        out = ''
        while num > 0:
            num, rem = divmod(num, 58)
            out = alphabet[rem] + out
        # preserve leading zero bytes as '1'
        for b in data:
            if b == 0:
                out = '1' + out
            else:
                break
        return out

    def _generate_cid(self, data: bytes) -> str:
        """Generate a CIDv0: base58btc(0x12 0x20 + SHA-256(data))."""
        sha256_hash = hashlib.sha256(data).digest()
        multihash = b'\x12\x20' + sha256_hash
        return self._b58encode(multihash)

    def _safe_path(self, cid: str) -> str:
        if not isinstance(cid, str) or not CID_RE.match(cid):
            raise ValueError("Invalid CID")
        path = os.path.realpath(os.path.join(self.cache_dir, cid))
        if not path.startswith(self.cache_dir + os.sep):
            raise ValueError("Invalid CID path")
        return path

    def add(self, content_dict: dict) -> str:
        content_bytes = json.dumps(content_dict, sort_keys=True).encode('utf-8')
        cid = self._generate_cid(content_bytes)
        if self._object_store is not None:
            from storage.objects import _bucket_for_namespace
            self._object_store.put_json(_bucket_for_namespace(self.namespace), f"objects/{cid}.json", content_dict)
            return cid
        file_path = self._safe_path(cid)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(content_dict, f, indent=2, sort_keys=True)
        return cid

    def cat(self, cid: str) -> dict:
        if not isinstance(cid, str) or not CID_RE.match(cid):
            raise ValueError("Invalid CID")
        if self._object_store is not None:
            from storage.objects import _bucket_for_namespace
            return self._object_store.get_json(_bucket_for_namespace(self.namespace), f"objects/{cid}.json")
        file_path = self._safe_path(cid)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"IPFS CID {cid} not found in local mock storage.")
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
