import os
import re
import json
import hashlib

CID_RE = re.compile(r'^Qm[1-9A-HJ-NP-Za-km-z]{44,50}$')


class IPFSStorage:
    """Local content-addressed metadata store (CIDv0-compatible mock IPFS)."""
    def __init__(self, cache_dir: str = ".ipfs_mock"):
        self.cache_dir = os.path.realpath(cache_dir)
        os.makedirs(self.cache_dir, exist_ok=True)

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
        file_path = self._safe_path(cid)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(content_dict, f, indent=2, sort_keys=True)
        return cid

    def cat(self, cid: str) -> dict:
        file_path = self._safe_path(cid)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"IPFS CID {cid} not found in local mock storage.")
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
