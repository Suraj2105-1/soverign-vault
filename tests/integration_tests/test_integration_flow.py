import requests
import json
import pytest

BASE_URL = "http://127.0.0.1:5000"

def test_api_integration_flow():
    # 1. Get initial status
    r = requests.get(f"{BASE_URL}/api/status")
    assert r.status_code == 200
    status_data = r.json()
    assert "dkgStatus" in status_data
    assert "contractAddresses" in status_data
    
    # 2. Run DKG Ceremony
    r = requests.post(f"{BASE_URL}/api/dkg/start")
    assert r.status_code == 200
    dkg_data = r.json()
    assert dkg_data["status"] == "success"
    assert "groupAddress" in dkg_data
    assert len(dkg_data["participants"]) == 5
    
    group_address = dkg_data["groupAddress"]
    
    # 3. Proactive Refresh
    r = requests.post(f"{BASE_URL}/api/dkg/refresh")
    assert r.status_code == 200
    refresh_data = r.json()
    assert refresh_data["status"] == "success"
    assert len(refresh_data["participants"]) == 5
    
    # 4. Create W3C DID Document
    holder_address = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
    holder_pubkey = "049e82e81fa9b1037995c6b0a088e482cf1f4bb988119e448add75db49b5c99984b2ad84d4f6eb13b38ef16fde81cc52"
    r = requests.post(f"{BASE_URL}/api/did/create", json={
        "address": holder_address,
        "publicKey": holder_pubkey
    })
    if r.status_code != 200:
        print("DID Create Response:", r.text)
    assert r.status_code == 200
    did_data = r.json()
    assert did_data["status"] == "success"
    assert "ipfsPointer" in did_data
    
    holder_did = did_data["did"]
    
    # 5. Resolve DID
    r = requests.post(f"{BASE_URL}/api/did/resolve", json={
        "did": holder_did
    })
    if r.status_code != 200:
        print("DID Resolve Response:", r.text)
    assert r.status_code == 200
    resolve_data = r.json()
    assert resolve_data["status"] == "success"
    assert resolve_data["doc"]["id"] == holder_did
    
    # 6. Issue VC with DKG threshold signing
    r = requests.post(f"{BASE_URL}/api/credential/issue", json={
        "holderDID": holder_did,
        "name": "Jane Doe",
        "degree": "MS in Computer Science",
        "gpa": "3.98",
        "age": 28,
        "income": 125000,
        "revocationIndex": 12
    })
    assert r.status_code == 200
    issue_data = r.json()
    assert issue_data["status"] == "success"
    assert "vc" in issue_data
    
    vc = issue_data["vc"]
    assert vc["credentialSubject"]["age"] == 28
    
    # 7. Generate ZK Age Range Proof (Age 28 satisfies [18, 150])
    r = requests.post(f"{BASE_URL}/api/proof/generate", json={
        "proofType": 0,
        "vc": vc,
        "minAge": 18,
        "maxAge": 150
    })
    assert r.status_code == 200
    proof_data = r.json()
    assert proof_data["status"] == "success"
    assert "solidityProof" in proof_data
    
    # 8. Verify ZK Proof On-chain
    verify_payload = {
        "proofType": 0,
        "solidityProof": proof_data["solidityProof"],
        "publicSignals": proof_data["publicSignals"],
        "holderDID": holder_address,
        "credentialHash": proof_data["credentialHash"],
        "nonce": proof_data["nonce"],
        "revocationListId": vc["credentialStatus"]["id"],
        "revocationIndex": vc["credentialStatus"]["statusListIndex"]
    }
    
    r = requests.post(f"{BASE_URL}/api/proof/verify", json=verify_payload)
    assert r.status_code == 200
    verify_res = r.json()
    if verify_res["status"] != "success":
        print("Verify Response:", verify_res)
    assert verify_res["status"] == "success"
    assert "txHash" in verify_res
    assert int(verify_res["gasUsed"]) > 0
    print(f"\n[INTEGRATION TEST] Successful verification! Gas used: {verify_res['gasUsed']}")
