import os
import re
import sys
import json
import time
import hmac
import uuid
import base64
import secrets
import threading
import subprocess
from datetime import datetime, timezone, timedelta

# Add project root to python path to resolve local modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from flask import Flask, request, jsonify
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

from dkg.pedersen_dkg import DKGParticipant
from dkg.proactive_refresh import ProactiveRefresher
from dkg.threshold_sign import (
    reconstruct_secret_key, get_eth_signed_message_hash, verify_ecdsa
)
import dkg.secp256k1_math as ec
from did.ipfs_storage import IPFSStorage
from did.did_resolver import DIDResolver
from did.vc_issuer import VCIssuer

# Secrets may come from HashiCorp Vault (SECRETS_BACKEND=vault) or .env.
# This must run before any module reads API_AUTH_TOKEN / STATE_ENCRYPTION_KEY.
from storage.secrets import load_secrets_from_vault
SECRETS_STATUS = load_secrets_from_vault()

from storage import repo
from storage.db import database_health, init_db
from storage.kv import create_proof_store
from storage.objects import init_object_store, object_store_status
from storage.queue import get_publisher, queue_status

# ---------------------------------------------------------------------------
# Configuration (all deployment-specific values come from environment vars)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEPLOYED_ADDRESSES_PATH = os.path.join(BASE_DIR, 'deployed_addresses.json')
STATE_FILE = os.path.join(BASE_DIR, 'zk', 'dkg_state.enc.json')
DKG_STATE_DB_NAME = 'dkg_state'

API_AUTH_TOKEN = os.environ.get('API_AUTH_TOKEN', '')
STATE_ENCRYPTION_KEY_HEX = os.environ.get('STATE_ENCRYPTION_KEY', '')
AUTO_DEPLOY = os.environ.get('AUTO_DEPLOY', '0') == '1'
DB_AUTO_CREATE = os.environ.get('DB_AUTO_CREATE', '1') == '1'
HOST = os.environ.get('HOST', '127.0.0.1')
PORT = int(os.environ.get('PORT', '5000'))

# Proof sessions live in Redis (TTL + atomic GETDEL) when REDIS_URL is set,
# otherwise an in-process TTL store keeps local development working.
proof_store = create_proof_store()
publisher = get_publisher()

APP_JSON_LIMIT = 1024 * 1024  # 1 MiB request cap
MAX_ATTACHMENT_LEN = 100_000
MAX_ATTRIBUTE_STR = 500
MAX_ATTR_KEYS = 50
PROOF_SESSION_TTL = 600       # seconds a generated proof may be submitted

ADDRESS_RE = re.compile(r'^0x[0-9a-fA-F]{40}$')
DID_RE = re.compile(r'^did:ethr:0x[0-9a-fA-F]{40}$')
HEX_RE = re.compile(r'^0x[0-9a-fA-F]+$')
ATTR_KEY_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,39}$')

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = APP_JSON_LIMIT

# ---------------------------------------------------------------------------
# Process-local DKG ceremony state (key shares held in memory only).
# Persistent data lives in PostgreSQL/SQLite, Redis, MinIO/S3 and the chain.
# ---------------------------------------------------------------------------
participants = [DKGParticipant(i, 2, 5) for i in range(1, 6)]
dkg_status = "idle"  # "idle", "complete"
group_address = ""
group_private_key = None
group_public_key = None
state_lock = threading.Lock()
dkg_lock = threading.Lock()

p_names = [
    "Zurich Issuer Node",
    "MIT Identity Authority",
    "Stanford Verification Hub",
    "Cambridge Trust Node",
    "Tokyo DID Issuer",
]

# ---------------------------------------------------------------------------
# Auth: every /api route except /api/health requires a bearer token.
# The token is injected by the reverse proxy / Vite dev proxy, never bundled
# into the browser. Role-level isolation belongs in the gateway in front.
# ---------------------------------------------------------------------------
@app.before_request
def require_api_token():
    if request.path == '/api/health':
        return None
    if not API_AUTH_TOKEN:
        return jsonify({"status": "error", "message": "Server misconfigured: API_AUTH_TOKEN is not set"}), 503
    header = request.headers.get('Authorization', '')
    token = header[7:].strip() if header.startswith('Bearer ') else ''
    if not hmac.compare_digest(token, API_AUTH_TOKEN):
        return jsonify({"status": "error", "message": "Unauthorized"}), 401
    return None

@app.errorhandler(413)
def too_large(_e):
    return jsonify({"status": "error", "message": "Request body too large"}), 413

# ---------------------------------------------------------------------------
# Encrypted state persistence (AES-256-GCM, key from env)
# ---------------------------------------------------------------------------
def _state_key():
    if not STATE_ENCRYPTION_KEY_HEX:
        return None
    try:
        key = bytes.fromhex(STATE_ENCRYPTION_KEY_HEX)
    except ValueError:
        return None
    return key if len(key) in (16, 24, 32) else None

def _encrypt_state(payload: dict):
    key = _state_key()
    if not key:
        return None
    nonce = get_random_bytes(12)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    ciphertext, tag = cipher.encrypt_and_digest(json.dumps(payload).encode('utf-8'))
    return {
        "v": 1,
        "nonce": base64.b64encode(nonce).decode(),
        "tag": base64.b64encode(tag).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
    }

def _decrypt_state(blob):
    key = _state_key()
    if not key or not isinstance(blob, dict):
        return None
    cipher = AES.new(key, AES.MODE_GCM, nonce=base64.b64decode(blob["nonce"]))
    plaintext = cipher.decrypt_and_verify(
        base64.b64decode(blob["ciphertext"]), base64.b64decode(blob["tag"])
    )
    return json.loads(plaintext.decode('utf-8'))

def save_dkg_state():
    """Persist DKG key material encrypted (AES-256-GCM) in the database.

    The encryption key comes from the environment / Vault and is never stored
    next to the ciphertext.
    """
    if not group_address or group_private_key is None:
        return
    if not _state_key():
        print("[DKG] STATE_ENCRYPTION_KEY not set; refusing to persist key material.")
        return
    try:
        payload = {
            "group_address": group_address,
            "group_private_key": hex(group_private_key),
            "shares": {str(p.id): hex(p.final_share) for p in participants if p.final_share is not None},
        }
        blob = _encrypt_state(payload)
        repo.save_state_blob(DKG_STATE_DB_NAME, blob)
    except Exception as e:
        print(f"[DKG] Failed to save encrypted state: {e}")

def load_dkg_state():
    global group_address, group_private_key, group_public_key, dkg_status
    if os.path.exists(os.path.join(BASE_DIR, 'dkg_state.json')):
        print("[DKG] WARNING: legacy plaintext dkg_state.json found; delete it and rotate keys.")
    state = None
    try:
        blob = repo.load_state_blob(DKG_STATE_DB_NAME)
        if blob is not None:
            state = _decrypt_state(blob)
    except Exception as e:
        print(f"[DKG] Failed to load encrypted state from database: {e}")
    if state is None and os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                blob = json.load(f)
            state = _decrypt_state(blob)
            if state is not None:
                # Migrate legacy file-based encrypted state into the database.
                repo.save_state_blob(DKG_STATE_DB_NAME, blob)
                print("[DKG] Migrated legacy encrypted state file into database.")
        except Exception as e:
            print(f"[DKG] Failed to load legacy encrypted state file: {e}")
    if not state:
        return
    try:
        group_address = state.get("group_address") or ""
        gpk = state.get("group_private_key")
        if not group_address or not gpk:
            return
        group_private_key = int(gpk, 16) if isinstance(gpk, str) else int(gpk)
        group_public_key = ec.point_mul(group_private_key, ec.get_generator())
        for pid, share in (state.get("shares") or {}).items():
            try:
                idx = int(pid)
                p = next(x for x in participants if x.id == idx)
                p.final_share = int(share, 16) if isinstance(share, str) else int(share)
                p.verification_key = ec.point_mul(p.final_share, ec.get_generator())
            except Exception:
                continue
        dkg_status = "complete"
        print(f"[DKG] Loaded encrypted state for group: {group_address}")
    except Exception as e:
        print(f"[DKG] Failed to restore encrypted state: {e}")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def run_helper(args, timeout=90):
    """Run zk/blockchain_helper.js and parse its JSON stdout."""
    try:
        res = subprocess.run(
            ["node", os.path.join(BASE_DIR, "zk", "blockchain_helper.js"), *args],
            capture_output=True, text=True, timeout=timeout, cwd=BASE_DIR,
        )
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "Blockchain helper timed out"}
    if res.returncode != 0:
        msg = (res.stderr or res.stdout or "blockchain helper failed").strip()
        # Never leak stack traces / internal paths to callers.
        return {"status": "error", "message": msg.splitlines()[-1][:300]}
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except Exception:
        return {"status": "error", "message": "Invalid blockchain helper response"}

def check_and_deploy():
    if not AUTO_DEPLOY:
        print("[SERVER] AUTO_DEPLOY disabled; expecting existing deployments.")
        return
    need_deploy = True
    if os.path.exists(DEPLOYED_ADDRESSES_PATH):
        try:
            with open(DEPLOYED_ADDRESSES_PATH, 'r', encoding='utf-8') as f:
                addrs = json.load(f)
            proxy_addr = addrs.get("zkCredentialVerifierProxy")
            if proxy_addr:
                res = run_helper(["health"], timeout=10)
                if res.get("status") == "success" and res.get("hasDeployment") is True:
                    need_deploy = False
        except Exception:
            pass
    if need_deploy:
        print("[SERVER] Deploying contracts...")
        out = run_helper(["deploy"], timeout=180)
        if out.get("status") != "success":
            print(f"[SERVER] Deployment failed: {out.get('message')}")
    else:
        print("[SERVER] Existing contracts found; skipping deployment.")

def public_participants(include_commitments=False):
    out = []
    for p in participants:
        item = {"id": p.id, "name": p_names[p.id - 1], "status": "verified" if dkg_status == "complete" else "idle"}
        if include_commitments and p.commitments:
            item["commitments"] = [f"0x{c[0]:064x}" for c in p.commitments]
        # Maintain the UI contract shape without exposing any key material.
        item["secret"] = ""
        item["shares"] = {}
        out.append(item)
    return out

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)

def _u32(val, name):
    try:
        n = int(val)
    except Exception:
        raise ValueError(f"{name} must be an integer")
    if isinstance(val, bool) or not (0 <= n < 2 ** 32):
        raise ValueError(f"{name} must be in [0, 2^32-1]")
    return n

def verify_vc(vc):
    """Verify a VC's issuer, expiry and threshold-group ECDSA signature."""
    if not isinstance(vc, dict):
        return False, "Invalid VC"
    issuer = vc.get("issuer")
    subject = vc.get("credentialSubject")
    proof = vc.get("proof")
    if not isinstance(issuer, str) or not DID_RE.match(issuer):
        return False, "Malformed VC issuer"
    if not isinstance(subject, dict) or not isinstance(proof, dict):
        return False, "Malformed VC subject or proof"
    if not group_address or issuer.split(":")[-1].lower() != group_address.lower():
        return False, "VC issuer is not this DKG group"
    exp = vc.get("expirationDate")
    if not isinstance(exp, str):
        return False, "VC missing expirationDate"
    try:
        exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
    except Exception:
        return False, "Invalid expirationDate"
    if exp_dt <= datetime.now(timezone.utc):
        return False, "VC expired"
    if group_public_key is None:
        return False, "Issuer public key not available"
    try:
        r = int(proof["r"], 16) if isinstance(proof["r"], str) else int(proof["r"])
        s = int(proof["s"], 16) if isinstance(proof["s"], str) else int(proof["s"])
        v = int(proof["v"])
        subject_hash = get_eth_signed_message_hash(json.dumps(subject, sort_keys=True).encode('utf-8'))
        if not verify_ecdsa(subject_hash, (r, s, v), group_public_key):
            return False, "Invalid VC signature"
    except Exception:
        return False, "Malformed VC signature"
    return True, ""

def validate_attributes(attrs):
    if not isinstance(attrs, dict):
        raise ValueError("customAttributes must be an object")
    if len(attrs) > MAX_ATTR_KEYS:
        raise ValueError("Too many customAttributes")
    cleaned = {}
    for k, v in attrs.items():
        if not isinstance(k, str) or not ATTR_KEY_RE.match(k) or k == "id":
            raise ValueError(f"Invalid attribute key: {k!r}")
        if isinstance(v, bool):
            cleaned[k] = v
        elif isinstance(v, (int, float)):
            if isinstance(v, float) and (v != v or v in (float('inf'), float('-inf'))):
                raise ValueError(f"Invalid numeric attribute: {k}")
            cleaned[k] = v
        elif isinstance(v, str):
            if len(v) > MAX_ATTRIBUTE_STR:
                raise ValueError(f"Attribute too long: {k}")
            cleaned[k] = v
        else:
            raise ValueError(f"Unsupported attribute type: {k}")
    return cleaned

def publish_event(event: dict) -> None:
    """Best-effort publish to RabbitMQ; DB writes remain the source of truth."""
    if not isinstance(event, dict):
        return
    try:
        publisher.publish(event)
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"}), 200

@app.route('/api/status', methods=['GET'])
def get_status():
    addresses = {}
    if os.path.exists(DEPLOYED_ADDRESSES_PATH):
        try:
            with open(DEPLOYED_ADDRESSES_PATH, 'r', encoding='utf-8') as f:
                addresses = json.load(f)
        except Exception:
            addresses = {}
    try:
        verification_logs = repo.recent_audit_logs(100)
    except Exception:
        verification_logs = []
    try:
        last_indexed = repo.latest_indexed_block()
    except Exception:
        last_indexed = 0
    return jsonify({
        "dkgStatus": dkg_status,
        "groupAddress": group_address,
        "contractAddresses": addresses,
        "verificationLogs": verification_logs,
        "participants": public_participants(),
        "storage": {
            "database": database_health(),
            "proofSessions": proof_store.backend,
            "objects": object_store_status(),
            "queue": queue_status(),
            "secrets": SECRETS_STATUS.get("backend", "env"),
        },
        "indexer": {"lastIndexedBlock": last_indexed},
    })

@app.route('/api/dkg/start', methods=['POST'])
def dkg_start():
    global dkg_status, group_address, group_private_key, group_public_key
    if dkg_status == "complete":
        return jsonify({"status": "error", "message": "DKG ceremony already completed"}), 409
    with dkg_lock:
        if dkg_status == "complete":
            return jsonify({"status": "error", "message": "DKG ceremony already completed"}), 409
        try:
            for p in participants:
                p.received_shares = {}
                p.final_share = None
                p.verification_key = None
                p.coeffs = []
                p.commitments = []

            all_commitments = {}
            for p in participants:
                all_commitments[p.id] = p.generate_polynomial()

            for p_send in participants:
                shares = p_send.get_shares_to_send()
                for recipient_id, share in shares.items():
                    p_recv = next(p for p in participants if p.id == recipient_id)
                    if not p_recv.verify_and_store_share(p_send.id, share, all_commitments[p_send.id]):
                        return jsonify({"status": "error", "message": "Share verification failed"}), 400

            final_shares = {}
            for p in participants:
                p.compute_final_share()
                final_shares[p.id] = p.final_share

            signer_ids = [1, 2, 3]
            new_private_key = reconstruct_secret_key(final_shares, signer_ids)
            new_public_key = ec.point_mul(new_private_key, ec.get_generator())
            pub_bytes = new_public_key[0].to_bytes(32, 'big') + new_public_key[1].to_bytes(32, 'big')
            from Crypto.Hash import keccak
            k = keccak.new(digest_bits=256)
            k.update(pub_bytes)
            new_address = "0x" + k.digest()[-20:].hex()

            group_id_hash = "0x" + keccak.new(digest_bits=256, data=b"dkg-group-1").digest().hex()
            blockchain_res = run_helper(["register-group", group_id_hash, new_address])
            if blockchain_res.get("status") != "success":
                return jsonify({"status": "error", "message": f"Group registration failed: {blockchain_res.get('message')}"}), 502

            group_private_key = new_private_key
            group_public_key = new_public_key
            group_address = new_address
            dkg_status = "complete"
            save_dkg_state()

            return jsonify({
                "status": "success",
                "groupAddress": group_address,
                "groupId": group_id_hash,
                "participants": public_participants(include_commitments=True),
            })
        except Exception:
            return jsonify({"status": "error", "message": "DKG ceremony failed"}), 500

@app.route('/api/dkg/refresh', methods=['POST'])
def dkg_refresh():
    global group_public_key
    if dkg_status != "complete":
        return jsonify({"status": "error", "message": "DKG ceremony has not been completed"}), 400
    with dkg_lock:
        try:
            refreshers = [ProactiveRefresher(i, 2, 5) for i in range(1, 6)]
            update_commitments = {}
            for r in refreshers:
                update_commitments[r.id] = r.generate_update_polynomial()
            for sender in refreshers:
                shares = sender.get_update_shares()
                for recipient_id, share in shares.items():
                    recipient = next(r for r in refreshers if r.id == recipient_id)
                    if not recipient.verify_and_store_update(sender.id, share, update_commitments[sender.id]):
                        return jsonify({"status": "error", "message": "Update verification failed"}), 400
            for idx, p in enumerate(participants):
                if p.final_share is None:
                    return jsonify({"status": "error", "message": "Missing share state; re-run DKG"}), 500
                old_share = p.final_share
                new_share = refreshers[idx].compute_new_share(old_share)
                p.final_share = new_share
                p.verification_key = ec.point_mul(new_share, ec.get_generator())
            final_shares = {p.id: p.final_share for p in participants}
            reconstructed = reconstruct_secret_key(final_shares, [1, 2, 3])
            if reconstructed != group_private_key:
                return jsonify({"status": "error", "message": "Refresh failed group-key consistency check"}), 500
            group_public_key = ec.point_mul(reconstructed, ec.get_generator())
            save_dkg_state()
            return jsonify({"status": "success", "participants": public_participants()})
        except Exception:
            return jsonify({"status": "error", "message": "Refresh failed"}), 500

@app.route('/api/did/create', methods=['POST'])
def did_create():
    data = request.get_json(silent=True) or {}
    did_address = data.get("address")
    public_key = data.get("publicKey")
    if not isinstance(did_address, str) or not ADDRESS_RE.match(did_address):
        return jsonify({"status": "error", "message": "Invalid address"}), 400
    if not isinstance(public_key, str) or not (2 <= len(public_key) <= 258):
        return jsonify({"status": "error", "message": "Invalid publicKey"}), 400
    pk_hex = public_key[2:] if public_key.startswith("0x") else public_key
    if len(pk_hex) % 2 != 0 or not re.fullmatch(r'[0-9a-fA-F]+', pk_hex):
        return jsonify({"status": "error", "message": "publicKey must be hex"}), 400
    try:
        did = f"did:ethr:{did_address.lower()}"
        ipfs_storage = IPFSStorage()
        did_doc = {
            "@context": "https://www.w3.org/ns/did/v1",
            "id": did,
            "verificationMethod": [{
                "id": f"{did}#keys-1",
                "type": "EcdsaSecp256k1VerificationKey2019",
                "controller": did,
                "publicKeyHex": "0x" + pk_hex,
            }],
            "authentication": [f"{did}#keys-1"],
            "service": [{
                "id": f"{did}#ipfs-pointer",
                "type": "IPFSMetadata",
                "serviceEndpoint": "",
            }],
        }
        ipfs_cid = ipfs_storage.add(did_doc)
        did_doc["service"][0]["serviceEndpoint"] = ipfs_cid
        ipfs_storage.add(did_doc)

        blockchain_res = run_helper(["register-did", did_address, "0x" + pk_hex, ipfs_cid])
        if blockchain_res.get("status") != "success":
            return jsonify({"status": "error", "message": "On-chain DID registration failed"}), 502
        try:
            repo.record_did(did, did_address.lower(), ipfs_cid)
            repo.add_audit_log(f"DID registered on-chain: {did} (CID {ipfs_cid})", "did")
        except Exception as e:
            print(f"[DB] Failed to record DID metadata: {e}")
        publish_event({
            "type": "did_created",
            "did": did,
            "controller": did_address.lower(),
            "ipfsPointer": ipfs_cid,
        })
        return jsonify({"status": "success", "did": did, "doc": did_doc, "ipfsPointer": ipfs_cid})
    except Exception:
        return jsonify({"status": "error", "message": "DID creation failed"}), 500

@app.route('/api/did/resolve', methods=['POST'])
def did_resolve():
    data = request.get_json(silent=True) or {}
    did = data.get("did")
    if not isinstance(did, str) or not DID_RE.match(did):
        return jsonify({"status": "error", "message": "Invalid DID"}), 400
    try:
        registry_addr = None
        if os.path.exists(DEPLOYED_ADDRESSES_PATH):
            with open(DEPLOYED_ADDRESSES_PATH, 'r', encoding='utf-8') as f:
                registry_addr = json.load(f).get("didRegistry")
        resolver = DIDResolver(registry_address=registry_addr)
        doc = resolver.resolve(did)
        return jsonify({"status": "success", "doc": doc})
    except FileNotFoundError:
        return jsonify({"status": "error", "message": "DID not found"}), 404
    except Exception:
        return jsonify({"status": "error", "message": "DID resolution failed"}), 500

@app.route('/api/credential/issue', methods=['POST'])
def credential_issue():
    if not group_address or group_private_key is None:
        return jsonify({"status": "error", "message": "DKG ceremony has not been completed yet"}), 400
    data = request.get_json(silent=True) or {}
    holder_did = data.get("holderDID")
    requested_index = data.get("revocationIndex")
    attachment_content = data.get("attachmentContent", "")
    if not isinstance(holder_did, str) or not DID_RE.match(holder_did):
        return jsonify({"status": "error", "message": "Invalid holderDID"}), 400
    if requested_index is not None and (not _is_int(requested_index) or not (0 <= requested_index < 1000)):
        return jsonify({"status": "error", "message": "revocationIndex must be an integer in [0, 999]"}), 400
    if not isinstance(attachment_content, str) or len(attachment_content) > MAX_ATTACHMENT_LEN:
        return jsonify({"status": "error", "message": "attachmentContent invalid or too large"}), 400
    try:
        custom_attributes = validate_attributes(data.get("customAttributes", {}))
        if attachment_content:
            attachment_storage = IPFSStorage(namespace="attachments")
            cid = attachment_storage.add({"content": attachment_content})
            custom_attributes["attachmentCID"] = cid
        from Crypto.Hash import keccak
        group_id_hash = "0x" + keccak.new(digest_bits=256, data=b"dkg-group-1").digest().hex()
        list_id_hash = "0x" + keccak.new(digest_bits=256, data=b"revocation-list-1").digest().hex()

        # Atomically reserve a revocation slot in the database (survives
        # restarts and is shared across processes, unlike the old in-memory set).
        try:
            revocation_index = repo.allocate_revocation_index(list_id_hash, requested_index)
        except repo.RevocationError as e:
            return jsonify({"status": "error", "message": e.message}), e.status_code

        try:
            res = run_helper(["init-revocation", list_id_hash])
            if res.get("status") != "success":
                repo.release_revocation_allocation(list_id_hash, revocation_index)
                return jsonify({"status": "error", "message": "Failed to initialize revocation status"}), 502
            exp_date = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat().replace("+00:00", "Z")
            issuer = VCIssuer(issuer_did=f"did:ethr:{group_address}", group_id=group_id_hash, group_address=group_address)
            vc = issuer.issue_credential(
                credential_id=f"urn:uuid:{uuid.uuid4()}",
                holder_did=holder_did,
                attributes=custom_attributes,
                status_list_id=list_id_hash,
                status_index=int(revocation_index),
                joint_private_key=group_private_key,
                expiration_date=exp_date,
            )
        except Exception:
            repo.release_revocation_allocation(list_id_hash, revocation_index)
            raise

        save_dkg_state()
        try:
            subject = vc.get("credentialSubject") or {}
            subject_hash = "0x" + get_eth_signed_message_hash(
                json.dumps(subject, sort_keys=True).encode('utf-8')
            ).hex()
            portal_type = data.get("portalType")
            if not isinstance(portal_type, str) or len(portal_type) > 64:
                portal_type = None
            repo.record_credential(vc, subject_hash, portal_type)
            repo.add_audit_log(
                f"Credential issued to {holder_did} at revocation index {revocation_index}",
                "credential",
            )
        except Exception as e:
            print(f"[DB] Failed to record credential metadata: {e}")
        publish_event({
            "type": "credential_issued",
            "credentialId": vc.get("id"),
            "holderDID": holder_did,
            "revocationIndex": revocation_index,
            "statusListId": list_id_hash,
        })
        return jsonify({"status": "success", "vc": vc})
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception:
        return jsonify({"status": "error", "message": "Credential issuance failed"}), 500

@app.route('/api/credential/revoke', methods=['POST'])
def credential_revoke():
    data = request.get_json(silent=True) or {}
    revocation_index = data.get("revocationIndex")
    if not _is_int(revocation_index) or not (0 <= revocation_index < 1000):
        return jsonify({"status": "error", "message": "revocationIndex must be an integer in [0, 999]"}), 400
    try:
        from Crypto.Hash import keccak
        list_id_hash = "0x" + keccak.new(digest_bits=256, data=b"revocation-list-1").digest().hex()
        if not repo.is_revocation_allocated(list_id_hash, revocation_index):
            return jsonify({"status": "error", "message": "No credential is assigned to that revocationIndex"}), 404
        res = run_helper(["set-revocation", list_id_hash, str(revocation_index), "true"])
        if res.get("status") != "success":
            return jsonify({"status": "error", "message": "On-chain revocation failed"}), 502
        try:
            repo.mark_revoked(list_id_hash, revocation_index)
            repo.add_audit_log(f"Credential at revocation index {revocation_index} revoked on-chain", "revocation")
        except Exception as e:
            print(f"[DB] Failed to record revocation metadata: {e}")
        publish_event({
            "type": "credential_revoked",
            "revocationIndex": revocation_index,
            "statusListId": list_id_hash,
        })
        return jsonify({"status": "success", "message": f"Credential at index {revocation_index} revoked."})
    except Exception:
        return jsonify({"status": "error", "message": "Revocation failed"}), 500

@app.route('/api/proof/generate', methods=['POST'])
def proof_generate():
    data = request.get_json(silent=True) or {}
    proof_type = data.get("proofType")
    vc = data.get("vc")
    if not _is_int(proof_type) or proof_type not in (0, 1, 3):
        return jsonify({"status": "error", "message": "Unsupported proof type"}), 400
    ok, err = verify_vc(vc)
    if not ok:
        return jsonify({"status": "error", "message": err}), 400
    subject = vc["credentialSubject"]
    status = vc.get("credentialStatus")
    if not isinstance(status, dict) or not isinstance(status.get("id"), str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}', status["id"]):
        return jsonify({"status": "error", "message": "Malformed credentialStatus"}), 400
    try:
        rev_index = _u32(status.get("statusListIndex"), "statusListIndex")
        if rev_index >= 1000:
            raise ValueError("statusListIndex out of range")
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400

    try:
        inputs = {}
        if proof_type == 0:
            inputs["age"] = str(_u32(subject.get("age"), "age"))
            inputs["minAge"] = str(_u32(data.get("minAge", 18), "minAge"))
            inputs["maxAge"] = str(_u32(data.get("maxAge", 150), "maxAge"))
            if int(inputs["minAge"]) > int(inputs["maxAge"]):
                raise ValueError("minAge must not exceed maxAge")
        elif proof_type == 1:
            inputs["income"] = str(_u32(subject.get("income"), "income"))
            inputs["threshold"] = str(_u32(data.get("threshold", 50000), "threshold"))
        else:
            inputs["creditScore"] = str(_u32(subject.get("creditScore"), "creditScore"))
            inputs["threshold"] = str(_u32(data.get("threshold", 700), "threshold"))
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400

    prover_res = run_helper_prover(proof_type, inputs)
    if prover_res.get("status") != "success":
        return jsonify({"status": "error", "message": "Proof generation failed"}), 500
    raw_signals = prover_res.get("publicSignals")
    solidity_proof = prover_res.get("solidityProof")
    if not isinstance(raw_signals, list) or not isinstance(solidity_proof, dict):
        return jsonify({"status": "error", "message": "Malformed prover output"}), 500
    try:
        public_signals = [int(x) for x in raw_signals]
    except Exception:
        return jsonify({"status": "error", "message": "Malformed prover output"}), 500
    if not public_signals or public_signals[0] != 1:
        return jsonify({"status": "error", "message": "Proof does not satisfy the requested policy"}), 400

    subject_hash = "0x" + get_eth_signed_message_hash(
        json.dumps(subject, sort_keys=True).encode('utf-8')
    ).hex()
    nonce = "0x" + secrets.token_hex(32)
    session = {
        "proofType": proof_type,
        "holderDID": subject.get("id"),
        "credentialHash": subject_hash,
        "revocationListId": status["id"].lower(),
        "revocationIndex": rev_index,
    }
    try:
        proof_store.put(nonce, session, PROOF_SESSION_TTL)
    except Exception:
        return jsonify({"status": "error", "message": "Proof session store unavailable"}), 503
    return jsonify({
        "status": "success",
        "proof": prover_res.get("proof"),
        "publicSignals": public_signals,
        "solidityProof": solidity_proof,
        "credentialHash": subject_hash,
        "nonce": nonce,
    })

def run_helper_prover(proof_type, inputs):
    """Run zk/prover_helper.js with a strict timeout."""
    try:
        res = subprocess.run(
            ["node", os.path.join(BASE_DIR, "zk", "prover_helper.js"), str(proof_type), json.dumps(inputs)],
            capture_output=True, text=True, timeout=90, cwd=BASE_DIR,
        )
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "Prover timed out"}
    if res.returncode != 0:
        return {"status": "error", "message": "prover failed"}
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except Exception:
        return {"status": "error", "message": "invalid prover response"}

@app.route('/api/proof/verify', methods=['POST'])
def proof_verify():
    data = request.get_json(silent=True) or {}
    proof_type = data.get("proofType")
    solidity_proof = data.get("solidityProof")
    public_signals = data.get("publicSignals")
    nonce = data.get("nonce")
    if not _is_int(proof_type) or proof_type not in (0, 1, 3):
        return jsonify({"status": "error", "message": "Unsupported proof type"}), 400
    if not isinstance(solidity_proof, dict) or not all(k in solidity_proof for k in ("a", "b", "c")):
        return jsonify({"status": "error", "message": "Malformed proof"}), 400
    if not isinstance(public_signals, list) or not all(_is_int(x) for x in public_signals):
        return jsonify({"status": "error", "message": "Malformed publicSignals"}), 400
    if not isinstance(nonce, str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}', nonce):
        return jsonify({"status": "error", "message": "Malformed nonce"}), 400

    try:
        session = proof_store.consume(nonce)
    except Exception:
        return jsonify({"status": "error", "message": "Proof session store unavailable"}), 503
    if not isinstance(session, dict):
        try:
            repo.add_audit_log(
                "Rejected proof verification: unknown, expired or already-used proof session",
                "verification",
            )
        except Exception:
            pass
        return jsonify({"status": "failed", "message": "Unknown, expired or already-used proof session"}), 400
    holder_did = session.get("holderDID")
    credential_hash = session.get("credentialHash")

    if session.get("proofType") != proof_type:
        _record_verification_event(
            proof_type=proof_type,
            holder_did=str(holder_did or ""),
            credential_hash=str(credential_hash or ""),
            nonce=nonce,
            success=False,
            error="Proof type mismatch",
            log_message=f"Rejected proof verification: proof type mismatch for nonce {nonce}",
        )
        return jsonify({"status": "failed", "message": "Proof type mismatch"}), 400
    if not isinstance(holder_did, str) or not DID_RE.match(holder_did):
        _record_verification_event(
            proof_type=proof_type,
            holder_did=str(holder_did or ""),
            credential_hash=str(credential_hash or ""),
            nonce=nonce,
            success=False,
            error="Invalid holder DID in credential",
            log_message=f"Rejected proof verification: invalid holder DID for nonce {nonce}",
        )
        return jsonify({"status": "failed", "message": "Invalid holder DID in credential"}), 400

    try:
        verify_res = run_helper([
            "verify-proof", str(proof_type),
            json.dumps(solidity_proof["a"]), json.dumps(solidity_proof["b"]), json.dumps(solidity_proof["c"]),
            json.dumps(public_signals), holder_did, credential_hash, nonce,
            session["revocationListId"], str(session["revocationIndex"]),
        ])
    except Exception:
        _record_verification_event(
            proof_type=proof_type,
            holder_did=holder_did,
            credential_hash=str(credential_hash or ""),
            nonce=nonce,
            success=False,
            error="Verification helper failed",
            log_message=f"Proof verification error for nonce {nonce}",
        )
        return jsonify({"status": "error", "message": "Verification failed"}), 500
    if verify_res.get("status") != "success":
        message = verify_res.get("message") or "Verification failed on-chain."
        _record_verification_event(
            proof_type=proof_type,
            holder_did=holder_did,
            credential_hash=str(credential_hash or ""),
            nonce=nonce,
            success=False,
            error=message,
            log_message=(
                f"On-chain Groth16 verification rejected for holder {holder_did} "
                f"(proof type {proof_type}): {message}"
            ),
        )
        return jsonify({"status": "failed", "message": message}), 200

    tx_hash = verify_res.get("txHash", "")
    gas_used = verify_res.get("gasUsed", "")
    block_number = verify_res.get("blockNumber", "")
    log_msg = (
        f"On-chain Groth16 verification succeeded.\n"
        f"- Proof type: {proof_type}\n"
        f"- Holder DID authenticated against active registry\n"
        f"- Tx: {tx_hash} (block {block_number}, gas {gas_used})"
    )
    _record_verification_event(
        proof_type=proof_type,
        holder_did=holder_did,
        credential_hash=str(credential_hash or ""),
        nonce=nonce,
        tx_hash=tx_hash,
        block_number=block_number,
        gas_used=gas_used,
        success=True,
        log_message=log_msg,
    )
    return jsonify({
        "status": "success",
        "txHash": tx_hash,
        "gasUsed": gas_used,
        "blockNumber": block_number,
        "log": log_msg,
    })

def _record_verification_event(
    *,
    proof_type,
    holder_did,
    credential_hash,
    nonce,
    tx_hash=None,
    block_number=None,
    gas_used=None,
    success,
    error=None,
    log_message=None,
):
    """Persist verification record + audit log and publish an async event."""
    try:
        repo.record_verification(
            proof_type=proof_type,
            holder_did=holder_did,
            credential_hash=credential_hash,
            nonce=nonce,
            tx_hash=tx_hash,
            block_number=block_number,
            gas_used=gas_used,
            success=success,
            error=error,
        )
        if log_message:
            repo.add_audit_log(log_message, "verification")
    except Exception as e:
        print(f"[DB] Failed to record verification result: {e}")
    publish_event({
        "type": "proof_verified",
        "proofType": proof_type,
        "holderDID": holder_did,
        "credentialHash": credential_hash,
        "nonce": nonce,
        "txHash": tx_hash,
        "blockNumber": block_number,
        "gasUsed": gas_used,
        "success": bool(success),
        "error": error,
    })

def bootstrap():
    """Initialise external storage and load persisted state on import.

    Runs for both `python zk/verification_server.py` and gunicorn imports.
    """
    init_db(create_tables=DB_AUTO_CREATE)
    init_object_store()
    check_and_deploy()
    load_dkg_state()

bootstrap()

if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=False)
