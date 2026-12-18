import json
import requests
from Crypto.Hash import keccak
from did.ipfs_storage import IPFSStorage

class DIDResolver:
    """Resolves W3C-compliant did:ethr documents from Ethereum registry and IPFS"""
    def __init__(self, registry_address: str = None, rpc_url: str = "http://127.0.0.1:8545", ipfs: IPFSStorage = None):
        self.registry_address = registry_address
        self.rpc_url = rpc_url
        self.ipfs = ipfs or IPFSStorage()
        
        # Local mock registry for offline fallback
        self._mock_registry = {}

    def _keccak256(self, data: bytes) -> bytes:
        k = keccak.new(digest_bits=256)
        k.update(data)
        return k.digest()

    def register_mock_did(self, did_address: str, controller: str, public_key_bytes: bytes, ipfs_ptr: str):
        """Register a mock DID for local/offline testing"""
        self._mock_registry[did_address.lower()] = {
            "controller": controller.lower(),
            "publicKey": public_key_bytes.hex(),
            "ipfsPointer": ipfs_ptr
        }

    def resolve(self, did: str) -> dict:
        """
        Resolve did:ethr:<address> to its W3C DID Document.
        Queries the blockchain DIDRegistry contract if available, otherwise falls back to local cache.
        """
        if not did.startswith("did:ethr:"):
            raise ValueError("Only 'did:ethr' method is supported.")
            
        address = did.split(":")[-1].lower()
        
        # Try resolving from contract via JSON-RPC
        if self.registry_address:
            try:
                # Selector: keccak("getDIDDocument(address)") -> 0x5b8a59e3
                selector = "5b8a59e3"
                padded_addr = address.replace("0x", "").zfill(64)
                data = "0x" + selector + padded_addr
                
                payload = {
                    "jsonrpc": "2.0",
                    "method": "eth_call",
                    "params": [{
                        "to": self.registry_address,
                        "data": data
                    }, "latest"],
                    "id": 1
                }
                
                response = requests.post(self.rpc_url, json=payload, timeout=2)
                if response.status_code == 200:
                    res_json = response.json()
                    result = res_json.get("result")
                    if isinstance(result, str) and result.startswith("0x") and len(result) > 2:
                        # Strict ABI decode of (address, bytes publicKey, string ipfsPointer, uint256 updated)
                        raw = bytes.fromhex(result[2:])
                        if len(raw) < 128:
                            raise ValueError("Malformed DIDRegistry return data")
                        words = [int.from_bytes(raw[i * 32:(i + 1) * 32], "big") for i in range(4)]
                        # words[0]=controller, words[1]=offset(publicKey), words[2]=offset(ipfsPointer), words[3]=updated
                        def _read_bytes(offset: int) -> bytes:
                            if offset < 0 or offset + 32 > len(raw):
                                raise ValueError("ABI offset out of bounds")
                            length = int.from_bytes(raw[offset:offset + 32], "big")
                            start = offset + 32
                            if length > len(raw) - start:
                                raise ValueError("ABI length out of bounds")
                            return raw[start:start + length]
                        ipfs_ptr = _read_bytes(words[2]).decode("utf-8")
                        if not ipfs_ptr:
                            raise FileNotFoundError("DID has no metadata document")
                        return self.ipfs.cat(ipfs_ptr)
            except Exception as e:
                pass

        # Fallback resolution
        if address in self._mock_registry:
            mock_doc = self._mock_registry[address]
            return self.ipfs.cat(mock_doc["ipfsPointer"])
            
        raise FileNotFoundError(f"DID {did} could not be resolved.")
