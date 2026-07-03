from typing import List, Tuple, Dict
from Crypto.Hash import keccak
import dkg.secp256k1_math as ec
import secrets

N = ec.get_order()
G = ec.get_generator()

def lagrange_coefficient(signer_ids: List[int], target_id: int) -> int:
    """
    Compute Lagrange coefficient lambda_i at x = 0 for target_id in signer_ids
    lambda_i = product(j / (j - i)) for j in S, j != i
    """
    num = 1
    den = 1
    for j in signer_ids:
        if j != target_id:
            num = (num * j) % N
            den = (den * (j - target_id)) % N
            
    inv_den = ec.mod_inv(den, N)
    return (num * inv_den) % N

def reconstruct_secret_key(shares: Dict[int, int], signer_ids: List[int]) -> int:
    """Reconstruct joint secret key from a threshold of shares using Lagrange interpolation"""
    secret = 0
    for pid in signer_ids:
        share = shares[pid]
        lambda_i = lagrange_coefficient(signer_ids, pid)
        secret = (secret + share * lambda_i) % N
    return secret

def eth_keccak256(message: bytes) -> bytes:
    """Compute Ethereum Keccak256 hash"""
    k = keccak.new(digest_bits=256)
    k.update(message)
    return k.digest()

def get_eth_signed_message_hash(message: bytes) -> bytes:
    """Apply standard \x19Ethereum Signed Message prefix"""
    prefix = f"\x19Ethereum Signed Message:\n{len(message)}".encode('utf-8')
    return eth_keccak256(prefix + message)

def sign_ecdsa(message_hash: bytes, private_key: int) -> Tuple[int, int, int]:
    """
    Generate a standard Ethereum-compatible ECDSA signature (r, s, v)
    using the private key on the secp256k1 curve.
    """
    z = int.from_bytes(message_hash, byteorder='big')
    
    while True:
        # Generate random nonce k
        k = secrets.randbelow(N - 1) + 1
        
        # Compute point R = k * G
        R = ec.point_mul(k, G)
        if R is None:
            continue
            
        r = R[0] % N
        if r == 0:
            continue
            
        # Compute s = k^-1 * (z + r * private_key) mod N
        inv_k = ec.mod_inv(k, N)
        s = (inv_k * (z + r * private_key)) % N
        if s == 0:
            continue
            
        # Enforce low-s (BIP-62 / Ethereum standard)
        # s must be <= N/2
        v = 27
        if R[1] % 2 != 0:
            v = 28
            
        if s > N // 2:
            s = N - s
            v = 27 if v == 28 else 28
            
        return r, s, v

def verify_ecdsa(message_hash: bytes, signature: Tuple[int, int, int], public_key: Tuple[int, int]) -> bool:
    """Verify an ECDSA signature (r, s) against a public key"""
    r, s, v = signature
    if not (0 < r < N and 0 < s < N):
        return False
        
    z = int.from_bytes(message_hash, byteorder='big')
    w = ec.mod_inv(s, N)
    u1 = (z * w) % N
    u2 = (r * w) % N
    
    # R' = u1 * G + u2 * pubkey
    p1 = ec.point_mul(u1, G)
    p2 = ec.point_mul(u2, public_key)
    R_prime = ec.point_add(p1, p2)
    
    if R_prime is None:
        return False
        
    return R_prime[0] % N == r
