import os
import json
import hashlib

class IPFSStorage:
    """Simulates an IPFS client, saving content-addressed metadata locally"""
    def __init__(self, cache_dir: str = ".ipfs_mock"):
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

    def _generate_cid(self, data: bytes) -> str:
        """Generate a mock base58 IPFS CIDv0 (starts with Qm)"""
        # Calculate SHA256 of the content
        sha256_hash = hashlib.sha256(data).digest()
        
        # Prepend IPFS multihash prefix: 0x12 (SHA-256), 0x20 (32 bytes length)
        multihash = b'\x12\x20' + sha256_hash
        
        # Base58 encoding helper (simplified for python standard library)
        alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
        num = int.from_bytes(multihash, byteorder='big')
        
        cid = ''
        while num > 0:
            num, remainder = divmod(num, 58)
            cid = alphabet[remainder] + cid
            
        return 'Qm' + cid

    def add(self, content_dict: dict) -> str:
        """Store a dictionary as a JSON document on mock IPFS and return its CID"""
        content_bytes = json.dumps(content_dict, sort_keys=True).encode('utf-8')
        cid = self._generate_cid(content_bytes)
        
        file_path = os.path.join(self.cache_dir, cid)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(content_dict, f, indent=2, sort_keys=True)
            
        return cid

    def cat(self, cid: str) -> dict:
        """Retrieve a JSON document from mock IPFS by its CID"""
        file_path = os.path.join(self.cache_dir, cid)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"IPFS CID {cid} not found in local mock storage.")
            
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
