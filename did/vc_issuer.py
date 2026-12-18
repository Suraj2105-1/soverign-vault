import json
from datetime import datetime, timezone
from typing import Dict, Tuple
from dkg.threshold_sign import get_eth_signed_message_hash, sign_ecdsa

class VCIssuer:
    """Issues W3C-compliant Verifiable Credentials with threshold signatures"""
    def __init__(self, issuer_did: str, group_id: str, group_address: str):
        self.issuer_did = issuer_did
        self.group_id = group_id
        self.group_address = group_address

    def build_credential_subject(self, holder_did: str, attributes: dict) -> dict:
        """Create the subject fields; reserved keys such as 'id' cannot be overridden."""
        subject = {
            "id": holder_did
        }
        for key, value in attributes.items():
            if key in ("id", "__proto__", "constructor", "prototype"):
                continue
            subject[key] = value
        return subject

    def create_unsigned_vc(self, credential_id: str, subject: dict, status_list_id: str, status_index: int, expiration_date: str = None) -> dict:
        """Construct a W3C-compliant Verifiable Credential 2.0 template"""
        vc = {
            "@context": [
                "https://www.w3.org/ns/credentials/v2",
                "https://schema.sovereignvault.org/contexts/v1"
            ],
            "id": credential_id,
            "type": ["VerifiableCredential", "SovereignVaultCredential"],
            "issuer": self.issuer_did,
            "validFrom": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "credentialSubject": subject,
            "credentialStatus": {
                "id": status_list_id,
                "type": "StatusList2021Entry",
                "statusListIndex": status_index,
                "statusListCredential": f"did:ethr:{self.group_address}#revocation-list"
            }
        }
        if expiration_date:
            vc["expirationDate"] = expiration_date
        return vc

    def hash_credential_subject(self, subject: dict) -> bytes:
        """
        Compute a stable hash of the credential subject.
        This represents the statement that is signed by the threshold group.
        """
        # Canonicalize JSON
        serialized = json.dumps(subject, sort_keys=True).encode('utf-8')
        return get_eth_signed_message_hash(serialized)

    def issue_credential(self, credential_id: str, holder_did: str, 
                         attributes: dict, status_list_id: str, status_index: int, 
                         joint_private_key: int, expiration_date: str = None) -> dict:
        """
        Complete issue flow: formats the credential and signs the subject hash
        using the reconstructed joint private key.
        """
        subject = self.build_credential_subject(holder_did, attributes)
        vc = self.create_unsigned_vc(credential_id, subject, status_list_id, status_index, expiration_date)
        
        # Hash subject data
        subject_hash = self.hash_credential_subject(subject)
        
        # Sign using ECDSA (represents aggregated DKG threshold signature)
        r, s, v = sign_ecdsa(subject_hash, joint_private_key)
        
        # Embed proof
        vc["proof"] = {
            "type": "Secp256k1ThresholdSignature2026",
            "proofPurpose": "assertionMethod",
            "verificationMethod": f"did:ethr:{self.group_address}#keys-1",
            "groupId": self.group_id,
            "r": hex(r),
            "s": hex(s),
            "v": v
        }
        
        return vc
