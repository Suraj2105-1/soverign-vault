import pytest
import secrets
import dkg.secp256k1_math as ec
from dkg.pedersen_dkg import DKGParticipant
from dkg.feldman_vss import FeldmanVSSDealer, FeldmanVSSReceiver
from dkg.threshold_sign import (
    reconstruct_secret_key,
    sign_ecdsa,
    verify_ecdsa,
    get_eth_signed_message_hash
)
from dkg.proactive_refresh import ProactiveRefresher

N = ec.get_order()
G = ec.get_generator()

def test_secp256k1_math():
    # Test point multiplication and addition
    priv = secrets.randbelow(N)
    pub = ec.point_mul(priv, G)
    assert pub is not None
    assert ec.point_add(pub, None) == pub
    assert ec.point_add(None, pub) == pub
    
    # Test modular inverse
    x = 123456789
    inv_x = ec.mod_inv(x, N)
    assert (x * inv_x) % N == 1

def test_feldman_vss():
    secret = 42
    t = 2
    n = 5
    
    dealer = FeldmanVSSDealer(secret, t, n)
    commitments = dealer.get_commitments()
    
    receivers = [FeldmanVSSReceiver(i, t) for i in range(1, n + 1)]
    
    # Verify shares
    for r in receivers:
        share = dealer.get_share_for(r.id)
        assert r.verify_share(share, commitments) is True
        # Verify invalid share fails
        assert r.verify_share(share + 1, commitments) is False

def test_pedersen_dkg_and_threshold_sign():
    t = 2  # threshold: 2 (need 3 signers)
    n = 5  # participants: 5
    
    participants = [DKGParticipant(i, t, n) for i in range(1, n + 1)]
    
    # Round 1: Generate commitments
    all_commitments = {}
    for p in participants:
        all_commitments[p.id] = p.generate_polynomial()
        
    # Round 2: Share exchange and verification
    for sender in participants:
        shares_to_send = sender.get_shares_to_send()
        for recipient_id, share in shares_to_send.items():
            recipient = next(r for r in participants if r.id == recipient_id)
            # Verify and store
            res = recipient.verify_and_store_share(sender.id, share, all_commitments[sender.id])
            assert res is True
            
    # Compute final shares
    final_shares = {}
    for p in participants:
        final_shares[p.id] = p.compute_final_share()
        
    # Reconstruct joint public key from commitments
    joint_pubkey = None
    for pid in all_commitments:
        # C_0 is commitments[0]
        joint_pubkey = ec.point_add(joint_pubkey, all_commitments[pid][0])
        
    # Verify that we can reconstruct the secret key from any t+1 (3) shares
    signer_ids = [1, 3, 5]
    reconstructed_secret = reconstruct_secret_key(final_shares, signer_ids)
    
    # Verify reconstructed secret matches joint public key
    reconstructed_pubkey = ec.point_mul(reconstructed_secret, G)
    assert reconstructed_pubkey == joint_pubkey
    
    # Threshold signing: Generate standard ECDSA signature from reconstructed secret
    message = b"SovereignVault Verification Test"
    msg_hash = get_eth_signed_message_hash(message)
    signature = sign_ecdsa(msg_hash, reconstructed_secret)
    
    assert verify_ecdsa(msg_hash, signature, joint_pubkey) is True

def test_proactive_refresh():
    t = 2
    n = 5
    
    participants = [DKGParticipant(i, t, n) for i in range(1, n + 1)]
    
    # Run DKG setup
    all_commitments = {}
    for p in participants:
        all_commitments[p.id] = p.generate_polynomial()
        
    for sender in participants:
        shares = sender.get_shares_to_send()
        for recipient_id, share in shares.items():
            recipient = next(r for r in participants if r.id == recipient_id)
            recipient.verify_and_store_share(sender.id, share, all_commitments[sender.id])
            
    old_shares = {}
    for p in participants:
        old_shares[p.id] = p.compute_final_share()
        
    # Verify DKG group key
    joint_pubkey = None
    for pid in all_commitments:
        joint_pubkey = ec.point_add(joint_pubkey, all_commitments[pid][0])
        
    # --- PROACTIVE REFRESH PHASE ---
    refreshers = [ProactiveRefresher(i, t, n) for i in range(1, n + 1)]
    
    # Each refresher generates an update polynomial
    update_commitments = {}
    for r in refreshers:
        update_commitments[r.id] = r.generate_update_polynomial()
        
    # Exchange update shares
    for sender in refreshers:
        shares = sender.get_update_shares()
        for recipient_id, share in shares.items():
            recipient = next(r for r in refreshers if r.id == recipient_id)
            res = recipient.verify_and_store_update(sender.id, share, update_commitments[sender.id])
            assert res is True
            
    # Compute new shares
    new_shares = {}
    for r in refreshers:
        new_shares[r.id] = r.compute_new_share(old_shares[r.id])
        
    # Check that new shares are different from old shares
    for i in range(1, n + 1):
        assert new_shares[i] != old_shares[i]
        
    # Reconstruct secret key using new shares
    signer_ids = [2, 3, 4]
    reconstructed_secret_new = reconstruct_secret_key(new_shares, signer_ids)
    
    # Verify joint public key remains unchanged
    new_pubkey = ec.point_mul(reconstructed_secret_new, G)
    assert new_pubkey == joint_pubkey
    
    # Verify signature from new reconstructed secret holds under the same group public key
    message = b"Post-Refresh Signature Test"
    msg_hash = get_eth_signed_message_hash(message)
    signature = sign_ecdsa(msg_hash, reconstructed_secret_new)
    assert verify_ecdsa(msg_hash, signature, joint_pubkey) is True
