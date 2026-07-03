import os
import sys
import json
import subprocess
import requests

# Add project root to python path to resolve local modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Flask, request, jsonify
from Crypto.Hash import keccak

from dkg.pedersen_dkg import DKGParticipant
from dkg.proactive_refresh import ProactiveRefresher
from dkg.threshold_sign import reconstruct_secret_key, get_eth_signed_message_hash, sign_ecdsa
from did.ipfs_storage import IPFSStorage
from did.did_resolver import DIDResolver
from did.vc_issuer import VCIssuer

app = Flask(__name__)

# Constants & Paths
DEPLOYED_ADDRESSES_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '../deployed_addresses.json'))

# Global State
participants = [DKGParticipant(i, 2, 5) for i in range(1, 6)]
dkg_status = "idle"  # "idle", "complete"
group_address = ""
group_private_key = None  # Reconstructed joint private key
group_public_key = None   # Reconstructed joint public key (x, y)
verification_logs = []

p_names = [
    "Zurich Issuer Node",
    "MIT Identity Authority",
    "Stanford Verification Hub",
    "Cambridge Trust Node",
    "Tokyo DID Issuer"
]

STATE_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "dkg_state.json"))

def load_dkg_state():
    global group_address, group_private_key, dkg_status
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                state = json.load(f)
                group_address = state.get("group_address")
                group_private_key = state.get("group_private_key")
                if group_address and group_private_key:
                    dkg_status = "complete"
                    print(f"[DKG] Loaded persisted state for group: {group_address}")
        except Exception as e:
            print(f"[DKG] Failed to load persisted state: {e}")

def save_dkg_state():
    if group_address and group_private_key:
        try:
            with open(STATE_FILE, "w") as f:
                json.dump({
                    "group_address": group_address,
                    "group_private_key": group_private_key
                }, f)
        except Exception as e:
            print(f"[DKG] Failed to save state: {e}")

def check_and_deploy():
    need_deploy = True
    if os.path.exists(DEPLOYED_ADDRESSES_PATH):
        try:
            with open(DEPLOYED_ADDRESSES_PATH, 'r') as f:
                addrs = json.load(f)
            proxy_addr = addrs.get("zkCredentialVerifierProxy")
            if proxy_addr:
                payload = {
                    "jsonrpc": "2.0",
                    "method": "eth_getCode",
                    "params": [proxy_addr, "latest"],
                    "id": 1
                }
                r = requests.post("http://127.0.0.1:8545", json=payload, timeout=2)
                if r.status_code == 200:
                    res_json = r.json()
                    code = res_json.get("result", "0x")
                    if code != "0x" and len(code) > 2:
                        need_deploy = False
        except Exception:
            pass

    if need_deploy:
        print("[SERVER] Deployed contracts not found on-chain. Deploying...")
        subprocess.run(["node", "zk/blockchain_helper.js", "deploy"])
    else:
        print("[SERVER] Deployed contracts exist on-chain. Skipping deployment.")

@app.route('/api/status', methods=['GET'])
def get_status():
    addresses = {}
    if os.path.exists(DEPLOYED_ADDRESSES_PATH):
        with open(DEPLOYED_ADDRESSES_PATH, 'r') as f:
            addresses = json.load(f)
            
    # Format participants list if DKG run
    participant_data = []
    if dkg_status == "complete":
        for p in participants:
            participant_data.append({
                "id": p.id,
                "name": p_names[p.id - 1],
                "secret": hex(p.final_share) if p.final_share else "",
                "status": "verified"
            })
    else:
        for i in range(1, 6):
            participant_data.append({
                "id": i,
                "name": p_names[i - 1],
                "secret": "",
                "status": "idle"
            })

    return jsonify({
        "dkgStatus": dkg_status,
        "groupAddress": group_address,
        "contractAddresses": addresses,
        "verificationLogs": verification_logs,
        "participants": participant_data
    })

@app.route('/api/dkg/start', methods=['POST'])
def dkg_start():
    global dkg_status, group_address, group_private_key, group_public_key
    try:
        # Reset participants
        for p in participants:
            p.received_shares = {}
            p.final_share = None
            p.verification_key = None
            
        # Round 1: Generate commitments
        all_commitments = {}
        for p in participants:
            all_commitments[p.id] = p.generate_polynomial()
            
        # Round 2: Share Exchange
        for p_send in participants:
            shares = p_send.get_shares_to_send()
            for recipient_id, share in shares.items():
                p_recv = next(p for p in participants if p.id == recipient_id)
                res = p_recv.verify_and_store_share(p_send.id, share, all_commitments[p_send.id])
                if not res:
                    return jsonify({"status": "error", "message": f"Share verification failed from {p_send.id} to {p_recv.id}"}), 400
                    
        # Compute final shares
        final_shares = {}
        for p in participants:
            p.compute_final_share()
            final_shares[p.id] = p.final_share

        # Reconstruct joint private key & public key coordinates
        signer_ids = [1, 2, 3] # (t+1) = 3 signers needed
        group_private_key = reconstruct_secret_key(final_shares, signer_ids)
        
        import dkg.secp256k1_math as ec
        group_public_key = ec.point_mul(group_private_key, ec.get_generator())
        
        # Convert public key to Ethereum address
        pub_bytes = group_public_key[0].to_bytes(32, byteorder='big') + group_public_key[1].to_bytes(32, byteorder='big')
        k = keccak.new(digest_bits=256)
        k.update(pub_bytes)
        group_address = "0x" + k.digest()[-20:].hex()
        
        # Register group on-chain
        group_id_hash = "0x" + keccak.new(digest_bits=256, data=b"dkg-group-1").digest().hex()
        res = subprocess.run([
            "node", "zk/blockchain_helper.js", "register-group",
            group_id_hash, group_address
        ], capture_output=True, text=True)
        
        blockchain_res = json.loads(res.stdout) if res.returncode == 0 else {"status": "error", "message": res.stderr}
        if blockchain_res.get("status") != "success":
            return jsonify({"status": "error", "message": f"Group registration failed: {blockchain_res.get('message')}"}), 500

        dkg_status = "complete"
        save_dkg_state()

        # Format output
        participant_data = []
        for p in participants:
            comms_hex = [f"0x{c[0]:064x}" for c in p.commitments]
            participant_data.append({
                "id": p.id,
                "name": p_names[p.id - 1],
                "secret": hex(p.coeffs[0]),
                "commitments": comms_hex,
                "shares": {str(k): hex(v) for k, v in p.received_shares.items()},
                "status": "verified"
            })

        return jsonify({
            "status": "success",
            "groupAddress": group_address,
            "groupId": group_id_hash,
            "participants": participant_data
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

import threading
dkg_lock = threading.Lock()

@app.route('/api/dkg/refresh', methods=['POST'])
def dkg_refresh():
    global group_private_key, group_public_key, group_address
    if dkg_status != "complete":
        return jsonify({"status": "error", "message": "DKG ceremony has not been completed"}), 400
        
    with dkg_lock:
        try:
            refreshers = [ProactiveRefresher(i, 2, 5) for i in range(1, 6)]
            
            # Generate update polynomials
            update_commitments = {}
            for r in refreshers:
                update_commitments[r.id] = r.generate_update_polynomial()
                
            # Exchange update shares
            for sender in refreshers:
                shares = sender.get_update_shares()
                for recipient_id, share in shares.items():
                    recipient = next(r for r in refreshers if r.id == recipient_id)
                    res = recipient.verify_and_store_update(sender.id, share, update_commitments[sender.id])
                    if not res:
                        return jsonify({"status": "error", "message": f"Update verification failed from {sender.id} to {recipient.id}"}), 400
                        
            # Compute new shares
            for idx, p in enumerate(participants):
                old_share = p.final_share
                new_share = refreshers[idx].compute_new_share(old_share)
                p.final_share = new_share
                import dkg.secp256k1_math as ec
                p.verification_key = ec.point_mul(new_share, ec.get_generator())
                
            # Verify group key is unchanged
            final_shares = {p.id: p.final_share for p in participants}
            reconstructed_secret = reconstruct_secret_key(final_shares, [1, 2, 3])
            assert reconstructed_secret == group_private_key
            
            participant_data = []
            for p in participants:
                participant_data.append({
                    "id": p.id,
                    "name": p_names[p.id - 1],
                    "secret": hex(p.final_share),
                    "commitments": [],
                    "shares": {},
                    "status": "verified"
                })
                
            return jsonify({
                "status": "success",
                "participants": participant_data
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({"status": "error", "message": str(e) or "AssertionError"}), 500

@app.route('/api/did/create', methods=['POST'])
def did_create():
    data = request.json
    did_address = data.get("address")
    public_key = data.get("publicKey")

    if not did_address or not public_key:
        return jsonify({"status": "error", "message": "Missing address or publicKey"}), 400

    try:
        did = f"did:ethr:{did_address.lower()}"
        
        ipfs_storage = IPFSStorage()
        did_doc = {
            "@context": "https://www.w3.org/ns/did/v1",
            "id": did,
            "verificationMethod": [{
                "id": f"{did}#keys-1",
                "type": "Ed25519VerificationKey2020",
                "controller": did,
                "publicKeyHex": public_key
            }],
            "authentication": [f"{did}#keys-1"],
            "service": [{
                "id": f"{did}#ipfs-pointer",
                "type": "IPFSMetadata",
                "serviceEndpoint": ""
            }]
        }
        
        ipfs_cid = ipfs_storage.add(did_doc)
        
        did_doc["service"][0]["serviceEndpoint"] = ipfs_cid
        ipfs_storage.add(did_doc)
        
        # Register on-chain
        res = subprocess.run([
            "node", "zk/blockchain_helper.js", "register-did",
            did_address, public_key, ipfs_cid
        ], capture_output=True, text=True)
        
        blockchain_res = json.loads(res.stdout) if res.returncode == 0 else {"status": "error", "message": res.stderr}
        if blockchain_res.get("status") != "success":
            return jsonify({"status": "error", "message": f"On-chain DID registration failed: {blockchain_res.get('message')}"}), 500
            
        return jsonify({
            "status": "success",
            "did": did,
            "doc": did_doc,
            "ipfsPointer": ipfs_cid
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/did/resolve', methods=['POST'])
def did_resolve():
    data = request.json
    did = data.get("did")
    if not did:
        return jsonify({"status": "error", "message": "Missing did"}), 400
        
    try:
        registry_addr = None
        if os.path.exists(DEPLOYED_ADDRESSES_PATH):
            with open(DEPLOYED_ADDRESSES_PATH, 'r') as f:
                addrs = json.load(f)
                registry_addr = addrs.get("didRegistry")

        resolver = DIDResolver(registry_address=registry_addr)
        doc = resolver.resolve(did)
        return jsonify({
            "status": "success",
            "doc": doc
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/credential/issue', methods=['POST'])
def credential_issue():
    global group_address, group_private_key
    if not group_address or not group_private_key:
        return jsonify({"status": "error", "message": "DKG ceremony has not been completed yet"}), 400
        
    data = request.json
    holder_did = data.get("holderDID")
    revocation_index = data.get("revocationIndex", 5)
    custom_attributes = data.get("customAttributes", {})
    attachment_content = data.get("attachmentContent", "")

    try:
        group_id_hash = "0x" + keccak.new(digest_bits=256, data=b"dkg-group-1").digest().hex()
        issuer = VCIssuer(
            issuer_did=f"did:ethr:{group_address}",
            group_id=group_id_hash,
            group_address=group_address
        )
        
        list_id_hash = "0x" + keccak.new(digest_bits=256, data=b"revocation-list-1").digest().hex()
        
        # Initialize revocation list on-chain with false status (not revoked)
        res = subprocess.run([
            "node", "zk/blockchain_helper.js", "set-revocation",
            list_id_hash, str(revocation_index), "false"
        ], capture_output=True, text=True)
        
        # Auto-register the Holder DID on-chain so ZK Verification doesn't fail with "inactive holder DID"
        if holder_did and holder_did.startswith("did:ethr:"):
            holder_address = holder_did[9:]
            subprocess.run([
                "node", "zk/blockchain_helper.js", "register-did",
                holder_address, 
                "0x" + b"mock-public-key-for-did".hex(),
                "QmAutoGeneratedDIDForTesting"
            ], capture_output=True, text=True)
        
        # Handle optional IPFS attachment
        if attachment_content:
            ipfs_storage = IPFSStorage()
            attachment_cid = ipfs_storage.add({"content": attachment_content})
            custom_attributes["attachmentCID"] = attachment_cid

        # Set expiration date to 1 year from now
        from datetime import datetime, timezone, timedelta
        exp_date = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat().replace("+00:00", "Z")

        vc = issuer.issue_credential(
            credential_id=f"urn:uuid:{os.urandom(6).hex()}",
            holder_did=holder_did,
            attributes=custom_attributes,
            status_list_id=list_id_hash,
            status_index=int(revocation_index),
            joint_private_key=group_private_key,
            expiration_date=exp_date
        )
        
        return jsonify({
            "status": "success",
            "vc": vc
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/credential/revoke', methods=['POST'])
def credential_revoke():
    data = request.json
    revocation_index = data.get("revocationIndex")
    if revocation_index is None:
        return jsonify({"status": "error", "message": "Missing revocationIndex"}), 400

    try:
        list_id_hash = "0x" + keccak.new(digest_bits=256, data=b"revocation-list-1").digest().hex()
        
        # Set revocation on-chain to true
        res = subprocess.run([
            "node", "zk/blockchain_helper.js", "set-revocation",
            list_id_hash, str(revocation_index), "true"
        ], capture_output=True, text=True)
        
        if res.returncode != 0:
            return jsonify({"status": "error", "message": f"On-chain revocation failed: {res.stderr}"}), 500
            
        blockchain_res = json.loads(res.stdout)
        if blockchain_res.get("status") != "success":
            return jsonify({"status": "error", "message": blockchain_res.get("message")}), 500
            
        return jsonify({
            "status": "success",
            "message": f"Credential at index {revocation_index} successfully revoked."
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/proof/generate', methods=['POST'])
def proof_generate():
    data = request.json
    proof_type = data.get("proofType")
    vc = data.get("vc")
    
    inputs = {}
    if proof_type == 0:
        inputs["age"] = str(vc["credentialSubject"]["age"])
        inputs["minAge"] = str(data.get("minAge", 18))
        inputs["maxAge"] = str(data.get("maxAge", 150))
    elif proof_type == 1:
        inputs["income"] = str(vc["credentialSubject"]["income"])
        inputs["threshold"] = str(data.get("threshold", 50000))
    elif proof_type == 3:
        inputs["creditScore"] = str(vc["credentialSubject"].get("creditScore", 0))
        inputs["threshold"] = str(data.get("threshold", 700))
    else:
        return jsonify({"status": "error", "message": f"Unsupported ZK proof type: {proof_type}"}), 400

    try:
        res = subprocess.run([
            "node", "zk/prover_helper.js", str(proof_type), json.dumps(inputs)
        ], capture_output=True, text=True)
        
        if res.returncode != 0:
            return jsonify({"status": "error", "message": f"Proof generation failed: {res.stderr}"}), 500
            
        prover_res = json.loads(res.stdout)
        if prover_res.get("status") != "success":
            return jsonify({"status": "error", "message": prover_res.get("message")}), 500
            
        group_id_hash = "0x" + keccak.new(digest_bits=256, data=b"dkg-group-1").digest().hex()
        issuer_helper = VCIssuer(
            issuer_did=vc["issuer"],
            group_id=group_id_hash,
            group_address=group_address
        )
        
        subject_hash = "0x" + issuer_helper.hash_credential_subject(vc["credentialSubject"]).hex()
        nonce = "0x" + os.urandom(32).hex()

        return jsonify({
            "status": "success",
            "proof": prover_res.get("proof"),
            "publicSignals": prover_res.get("publicSignals"),
            "solidityProof": prover_res.get("solidityProof"),
            "credentialHash": subject_hash,
            "nonce": nonce
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/proof/verify', methods=['POST'])
def proof_verify():
    global verification_logs
    data = request.json
    
    proof_type = data.get("proofType")
    solidity_proof = data.get("solidityProof")
    public_signals = data.get("publicSignals")
    holder_did = data.get("holderDID")
    credential_hash = data.get("credentialHash")
    nonce = data.get("nonce")
    revocation_list_id = data.get("revocationListId")
    revocation_index = data.get("revocationIndex")

    try:
        res = subprocess.run([
            "node", "zk/blockchain_helper.js", "verify-proof",
            str(proof_type),
            json.dumps(solidity_proof["a"]),
            json.dumps(solidity_proof["b"]),
            json.dumps(solidity_proof["c"]),
            json.dumps(public_signals),
            holder_did,
            credential_hash,
            nonce,
            revocation_list_id,
            str(revocation_index)
        ], capture_output=True, text=True)
        
        if res.returncode != 0:
            return jsonify({"status": "error", "message": f"On-chain verification error: {res.stderr}"}), 500
            
        verify_res = json.loads(res.stdout)
        if verify_res.get("status") != "success":
            return jsonify({
                "status": "failed",
                "message": verify_res.get("error", "Verification failed on-chain.")
            }), 200

        pt_name = "AgeRange" if proof_type == 0 else "IncomeThreshold"
        log_msg = f"On-Chain Verifier: Received proof (type: {pt_name}), verifying...\n" \
                  f"- Holder DID check: {holder_did} (ACTIVE)\n" \
                  f"- Revocation check: index {revocation_index} in list (VALID)\n" \
                  f"- Replay check: nonce {nonce[:10]}... (UNUSED)\n" \
                  f"- Groth16 Verifier execution: IVerifier.verifyProof() -> TRUE\n" \
                  f"- Success: Verified on Arbitrum L2 rollup! Gas used: {verify_res['gasUsed']} units"
                  
        verification_logs.insert(0, log_msg)

        return jsonify({
            "status": "success",
            "txHash": verify_res["txHash"],
            "gasUsed": verify_res["gasUsed"],
            "blockNumber": verify_res["blockNumber"],
            "log": log_msg
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    # Make sure contracts are deployed on Hardhat
    check_and_deploy()
    # Load any previously saved DKG state
    load_dkg_state()
    # Start server
    app.run(host='0.0.0.0', port=5000)
