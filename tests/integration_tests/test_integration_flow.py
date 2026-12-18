import os
import json
import requests

BASE_URL = os.environ.get("TEST_BASE_URL", "http://127.0.0.1:5000")
HEADERS = {"Authorization": f"Bearer {os.environ.get('API_AUTH_TOKEN', '')}"}


def post(path, payload=None):
    return requests.post(f"{BASE_URL}{path}", json=payload, headers=HEADERS, timeout=180)


def test_api_integration_flow():
    # 1. Health + initial status
    assert requests.get(f"{BASE_URL}/api/health", timeout=10).status_code == 200
    r = requests.get(f"{BASE_URL}/api/status", headers=HEADERS, timeout=10)
    assert r.status_code == 200
    status_data = r.json()
    assert "dkgStatus" in status_data
    assert "contractAddresses" in status_data

    # 2. Run DKG Ceremony
    r = post("/api/dkg/start")
    if r.status_code != 200:
        # already completed in a previous run is acceptable
        assert r.status_code == 409
        group_address = requests.get(f"{BASE_URL}/api/status", headers=HEADERS, timeout=10).json()["groupAddress"]
    else:
        dkg_data = r.json()
        assert dkg_data["status"] == "success"
        assert "groupAddress" in dkg_data
        assert len(dkg_data["participants"]) == 5
        group_address = dkg_data["groupAddress"]
    assert group_address

    # 3. Proactive Refresh
    r = post("/api/dkg/refresh")
    assert r.status_code == 200
    assert r.json()["status"] == "success"

    # 4. Register the holder DID (must be signed by the holder's own address)
    holder_address = os.environ.get("TEST_HOLDER_ADDRESS", "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266")
    holder_pubkey = "04" + "ab" * 32
    r = post("/api/did/create", {"address": holder_address, "publicKey": holder_pubkey})
    assert r.status_code == 200, r.text
    did_data = r.json()
    assert did_data["status"] == "success"
    holder_did = did_data["did"]

    # 5. Resolve DID
    r = post("/api/did/resolve", {"did": holder_did})
    assert r.status_code == 200, r.text
    assert r.json()["doc"]["id"] == holder_did

    # 6. Issue VC with DKG signing
    r = post("/api/credential/issue", {
        "holderDID": holder_did,
        "customAttributes": {"name": "Jane Doe", "age": 28, "income": 125000, "creditScore": 780},
    })
    assert r.status_code == 200, r.text
    issue_data = r.json()
    assert issue_data["status"] == "success"
    vc = issue_data["vc"]
    assert vc["credentialSubject"]["age"] == 28

    # 7. Generate ZK Age Range Proof
    r = post("/api/proof/generate", {"proofType": 0, "vc": vc, "minAge": 18, "maxAge": 150})
    assert r.status_code == 200, r.text
    proof_data = r.json()
    assert proof_data["status"] == "success"
    assert "solidityProof" in proof_data

    # 8. Verify ZK Proof On-chain using the server-issued proof session
    verify_payload = {
        "proofType": 0,
        "solidityProof": proof_data["solidityProof"],
        "publicSignals": proof_data["publicSignals"],
        "nonce": proof_data["nonce"],
    }
    r = post("/api/proof/verify", verify_payload)
    assert r.status_code == 200, r.text
    verify_res = r.json()
    assert verify_res["status"] == "success", verify_res
    assert "txHash" in verify_res
    assert int(verify_res["gasUsed"]) > 0

    # 9. Replay of the same nonce must fail
    r = post("/api/proof/verify", verify_payload)
    assert r.status_code == 400
