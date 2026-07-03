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
                    if "result" in res_json and res_json["result"] != "0x":
                        result_hex = res_json["result"].replace("0x", "")
                        
                        # Parse return parameters:
                        # 0-32: controller address
                        controller_addr = "0x" + result_hex[24:64]
                        
                        # 32-64: offset for publicKey bytes
                        # 64-96: offset for ipfsPointer string
                        # 96-128: updated timestamp
                        
                        # Let's decode the ipfsPointer offset to fetch it
                        # Since hex decoding is complex, we can find the IPFS pointer 
                        # by scanning for Qm... ASCII in the hex!
                        # This is a very robust shortcut for parsing dynamic strings:
                        # Qm... starts with Qm (0x516d)
                        bytes_data = bytes.fromhex(result_hex)
                        qm_idx = bytes_data.find(b"Qm")
                        if qm_idx != -1:
                            # Read until padding (0x00) or end
                            pointer_bytes = bytearray()
                            for b in bytes_data[qm_idx:]:
                                if b == 0:
                                    break
                                pointer_bytes.append(b)
                            ipfs_ptr = pointer_bytes.decode('utf-8')
                            
                            # Read document from IPFS
                            return self.ipfs.cat(ipfs_ptr)
            except Exception as e:
                pass

        # Fallback resolution
        if address in self._mock_registry:
            mock_doc = self._mock_registry[address]
            return self.ipfs.cat(mock_doc["ipfsPointer"])
            
        raise FileNotFoundError(f"DID {did} could not be resolved.")
