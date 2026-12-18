# SovereignVault — Security & Production-Readiness Audit

**Date:** 2026-12-18
**Scope:** `zk/`, `contracts/`, `dkg/`, `did/`, `circuits/`, `frontend/`, tests, Docker/Compose, repo hygiene
**Verdict (original review):** ❌ **Do not ship / do not connect real identity data.** The original build was a demo/UI prototype with critical bypasses. The code in this repo has since been hardened per the checklist below; see §10 "Remediation status" for what is fixed in code versus what still requires infrastructure/ceremony/audit work outside this repo.

---

## 1. Executive summary

| # | Severity | Finding | Location |
|---|----------|---------|----------|
| C-01 | Critical | Proof generation trusts arbitrary client-supplied "VC" data. Anyone can self-assert age/income/credit and get a valid on-chain proof. | `zk/verification_server.py:442-493`, `circuits/*.circom` |
| C-02 | Critical | All DKG secret shares are returned to unauthenticated HTTP callers; full group private key reconstructed on one server and stored in plaintext. | `zk/verification_server.py:97-129, 131-208, 213-268, 57-66` |
| C-03 | Critical | Groth16 trusted setup uses public fixed entropy. Toxic waste is trivially recoverable → anyone can forge proofs. | `zk/setup_trusted.js:30, 72`, `circuits/*.zkey`, `circuits/*.ptau` |
| C-04 | Critical | Privileged owner wallet private key is hardcoded in source (`0xac0974…ff80`, Hardhat account #0) and used for all on-chain actions. | `zk/blockchain_helper.js:26-31` |
| C-05 | Critical | No backend authentication/authorization at all. Every API can be called by anyone; role-based access is UI-only with hardcoded credentials in the JS bundle. | `zk/verification_server.py`, `frontend/src/App.tsx:595-613, 836-863` |
| C-06 | Critical | ZK proofs are not bound to holder, credential, nonce, revocation list, or scope. Replay and revocation bypass are trivial. | `contracts/ZKCredentialVerifier.sol:117-191`, `circuits/*.circom` |
| C-07 | High | "DKG" and "threshold signing" are simulated in one process with the full key reconstructed server-side; state is inconsistent after restart/refresh. | `dkg/`, `zk/verification_server.py`, `did/vc_issuer.py:53-80` |
| C-08 | High | Checkout, subscription auth codes, MetaMask login and role gating are fake/client-side. Anyone gets paid features for free; auth codes are in the bundle. | `frontend/src/App.tsx:595-863` |
| H-01 | High | Membership circuit is under-constrained (`pathIndices` not boolean) and the Merkle `root` is supplied by the caller instead of an anchor. | `circuits/CredentialMembership.circom:19-59` |
| H-02 | High | DID registry allows squatting/claiming any address; revocation registry allows front-running predictable status-list IDs. | `contracts/DIDRegistry.sol:35-50`, `contracts/RevocationRegistry.sol:33-53` |
| H-03 | High | DID resolver parses ABI output by scanning for `Qm` bytes (poisonable) and mock IPFS `cat()` has a path-traversal bug; files stored in plaintext. | `did/did_resolver.py:39-95`, `did/ipfs_storage.py:30-48` |
| H-04 | High | Proofs are generated server-side, so the "privacy server" receives raw PII and the central server can fabricate proofs. | `zk/verification_server.py:442-493`, `frontend/src/App.tsx:1189-1212` |
| H-05 | High | `ThresholdSigner` is never used in verification; `ecrecover` lacks low-s/v checks; ownership is a single EOA. | `contracts/ThresholdSigner.sol`, `contracts/ZKCredentialVerifier.sol` |
| H-06 | High | Credential subject can be overridden via `customAttributes.id`; 48-bit credential IDs; shared default revocation index; auto-registers holder DIDs with mock keys. | `did/vc_issuer.py:13-19`, `zk/verification_server.py:347-410` |
| H-07 | High | Centralized backend does subprocess-per-request, auto-deploys contracts, runs Flask dev server on `0.0.0.0`, no rate limiting, unbounded logs. Trivial DoS. | `zk/verification_server.py:68-95, 495-560` |
| H-08 | High | Product/UI makes false claims ("Arbitrum L2", fixed "89,772 gas", "on-chain StatusList2021", "threshold" flows) — consumer-protection/trust risk. | `frontend/src/App.tsx:1337, 1424, 1447`, `zk/verification_server.py:534-541` |
| H-09 | High | Test suite is broken/inconsistent (arity mismatch, missing assertions, integration payload mismatch) and never exercises real verifiers. Green DKG unit tests give false confidence. | `tests/`, `l2/gas_benchmarker.js` |
| M-01 | Medium | UUPS contract lacks storage gap, emits incomplete event, no zero-address checks, single owner can swap verifiers/upgrade. | `contracts/ZKCredentialVerifier.sol:91-102, 203` |
| M-02 | Medium | Docker/Compose broken and insecure: frontend command runs at repo root (no `dev` script), root user, dev servers, no healthchecks, no `.dockerignore`, unpinned deps. | `Dockerfile`, `docker-compose.yml`, `package.json`, `requirements.txt` |
| M-03 | Medium | Repo hygiene: one-off code-mutation scripts, 200 KB text dumps, stale backups, template README, no LICENSE, no CI, no `.env.example`. | repo root, `frontend/` |
| M-04 | Low | Custom pure-Python secp256k1, non-constant-time comparisons, unused `feldman_vss`, non-standard mock CID, error/stderr leakage. | `dkg/*.py`, `did/ipfs_storage.py` |

**What is good:** UUPS constructor calls `_disableInitializers()`, `onlyOwner` upgrade guard, reentrancy guard on the verify function, low-s normalization in `sign_ecdsa`, unit tests for the DKG math pass (4/4), generated snarkjs verifiers match the `verifyProof` selectors, generated/state files are git-ignored. These are worth keeping.

---

## 2. Critical findings in detail

### C-01 — Identity verification can be bypassed by anyone
**Where:** `zk/verification_server.py:442-493` (`/api/proof/generate`), `circuits/AgeRangeProof.circom`, `IncomeThresholdProof.circom`, `CreditScoreProof.circom`

The circuit only proves: *"I know a private integer `age` with `minAge <= age <= maxAge`"*. It does **not** prove that `age` comes from a valid, issuer-signed credential, nor who the holder is. `/api/proof/generate` takes the whole `vc` object from the request body and reads `vc["credentialSubject"]["age"]` / `.income` / `.creditScore` directly. Nothing verifies the VC's threshold signature, issuer, expiry, or subject.

**Exploit**
```bash
curl -X POST http://host:5000/api/proof/generate -H 'Content-Type: application/json' -d '{
  "proofType": 1,
  "vc": {"credentialSubject": {"income": 999999999}},
  "threshold": 50000
}'
# -> valid Groth16 proof -> POST /api/proof/verify -> on-chain CredentialVerified event
```
No credential, no DID, no wallet signature required.

**Fix**
- Generate proofs **in the holder's wallet**, never from client-supplied raw VC data on the server. The wallet must hold a VC whose issuer signature it verified.
- The circuit must prove possession of a valid credential: verify the issuer's signature (or a commitment signed by the issuer) *inside* the circuit, and expose `isValid` plus binding public signals. This is a non-trivial redesign; prefer an audited stack (BBS+ / AnonCreds / SD-JWT VC) — see §7.
- On the server: remove `/api/proof/generate` entirely, or at minimum require an authenticated session, verify the VC signature against the registered issuer key, and only accept the VC from server-side storage (never from request JSON).

---

### C-02 — Issuer root key and all shares leak over unauthenticated HTTP
**Where:** `zk/verification_server.py:97-129` (`/api/status`), `z:188-206` (`/api/dkg/start`), `z:250-263` (`/api/dkg/refresh`), `z:43-66` (`dkg_state.json`)

- `/api/status` returns, for every participant, `"secret": hex(p.final_share)` — all 5 final Shamir shares. Any 3 reconstruct the group private key.
- `/api/dkg/start` returns `"secret": hex(p.coeffs[0])` and every received share.
- `/api/dkg/refresh` returns every refreshed `final_share`.
- `save_dkg_state()` writes `group_private_key` in plaintext JSON on the web server's disk.
- The server reconstructs the full private key in memory (`verification_server.py:163`) and signs with it (`did/vc_issuer.py:67`).

**Exploit:** `curl http://host:5000/api/status | jq '.participants[].secret'` → run Lagrange interpolation → forge issuer signatures for arbitrary credentials. Or read `dkg_state.json` after any file-read/LFI/backup leak.

**Fix (immediate stopgap):** delete `"secret"`/`"shares"`/`"commitments"` from all API responses; never print or persist shares; never reconstruct the joint key outside a real threshold protocol.
**Fix (proper):** split DKG into independent, authenticated nodes with TLS + signed protocol messages; use an audited threshold ECDSA library (GG18/GG20) or per-issuer keys in KMS/HSM. Shards must live in separate HSMs/nodes. Nothing in the HTTP API should ever return a share.

---

### C-03 — Trusted setup is forgeable (fixed public entropy)
**Where:** `zk/setup_trusted.js:30, 72`

```js
run(`npx snarkjs powersoftau contribute "${tempPtau0}" "${tempPtau1}" ... -e="randomentropystring"`);
...
run(`npx snarkjs zkey contribute "${zkey0}" "${zkeyFinal}" ... -e="circuitentropystring"`);
```
Both the Powers-of-Tau and the circuit-specific contribution use **public, hardcoded entropy**. A single deterministic contributor means the toxic waste (τ, α, β, γ, δ) is computable by anyone. With it, an attacker can forge a valid proof for *any* public input without a witness. Additionally, `bin/circom.exe` is a Windows-only untracked binary and there is no reproducible build/verification.

**Fix**
- Treat all current `*.zkey`, `*.ptau`, `*_verification_key.json`, `*Verifier.sol` as **compromised**. Delete and regenerate.
- Use a public, verified Powers-of-Tau (e.g. Hermez/Polygon `powersOfTau28_hez_final_*.ptau`, verify its transcript hash), then run a **multi-party circuit ceremony** with at least 3 independent contributors using fresh CSPRNG entropy (ideally air-gapped machines). Record contribution hashes publicly.
- Verify before deploy: `snarkjs powersoftau verify`, `snarkjs zkey verify <r1cs> <ptau> <zkey>`, and confirm the deployed verifier bytecode/constants match the audited `zkey` (export vkey hash into deployment artifacts).
- Pin `circom` and `snarkjs` versions in Linux CI; remove the hardcoded Windows binary path.

---

### C-04 — Hardcoded privileged private key
**Where:** `zk/blockchain_helper.js:29`

```js
const wallet = new ethers.Wallet("0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80", provider);
```
This well-known Hardhat test key is the owner of `ThresholdSigner` and the only wallet used for DID registration, revocation updates and verification transactions. Anyone with the repo can take over every privileged on-chain action on any network where this key was used, and drain the account.

**Fix**
- Remove the literal from source. Load from `process.env.SIGNER_KEY` / KMS / HSM. Use a hardware wallet or managed signer in production.
- Never use a dev key on a public network; rotate/abandon all deployments using it.
- Move signing behind a dedicated relayer/issuer service with its own auth and rate limits. Transfer ownership of deployed contracts to a multisig + timelock.

---

### C-05 — No authentication or authorization; client-side roles and hardcoded credentials
**Where:** whole Flask API; `frontend/src/App.tsx:595-613, 836-863`

- Every endpoint is open: `/api/dkg/start`, `/api/dkg/refresh`, `/api/did/create`, `/api/credential/issue`, `/api/credential/revoke`, `/api/proof/verify`. Any anonymous caller can mint arbitrary credentials, revoke any index, run DKG, or trigger on-chain transactions from the privileged wallet.
- Frontend contains `CREDENTIALS` (`admin/sv-admin-2026`, `holder/sv-holder-2026`, `verifier/sv-verifier-2026`, all issuers `sv-issuer-2026`) and `getAuthCode()`; all of these ship in the public JS bundle.
- `handleLogin` never checks `subCode`; if MetaMask is absent it simply proceeds ("simulated wallet for testing").
- Roles are React state only; nothing is enforced server-side.

**Fix**
- Remove hardcoded credentials and simulated login. Implement server-side sessions (OIDC/OAuth2 or SIWE), RBAC middleware per route/role, and derive UI capabilities from server-issued claims.
- Protect issuer/admin actions with separate authorization scopes. Issuance/revocation must verify the authenticated issuer owns that credential/list.
- Rotate/remove `sv-*-2026` strings from code, git history and deployed bundles.

---

### C-06 — Proofs are not bound to holder, credential, nonce, revocation, or scope
**Where:** `contracts/ZKCredentialVerifier.sol:117-191`; circuits

The contracts receive `holderDID`, `credentialHash`, `nonce`, `revocationListId`, `revocationIndex` as separate arguments, but none of these are public inputs of the SNARK. The contract only checks:
1. `nonce` was not used before (any arbitrary `bytes32`, chosen by the caller),
2. `holderDID` is *some* active DID,
3. the caller-chosen `(revocationListId, revocationIndex)` is not revoked,
4. the Groth16 proof verifies for the policy's own public signals (`isValid`, threshold/age bounds),
5. `publicSignals[0] == 1`.

**Exploits**
- **Replay forever:** take any valid proof and submit it again with a fresh random `nonce` — the proof doesn't include the nonce, so the anti-replay map is theatre.
- **Verify as someone else:** use your own valid proof but pass any active `holderDID` (e.g. a victim's) and any `credentialHash`; the event `CredentialVerified(victim, fakeCredentialHash, …)` is emitted.
- **Revocation bypass:** pass another `revocationListId`/`revocationIndex` that is not revoked instead of the credential's actual status entry. Server accepts them verbatim from request JSON (`verification_server.py:503-521`).

**Fix**
- Make `credentialCommitment/hash`, `holderCommitment`, `nonce`, `scope/domain`, `revocationListId` and `revocationIndex` **public inputs of the circuit**, and have the contract enforce equality between the proof signals and the expected values. Example binding layout:
  - `publicSignals = [isValid, policyParams..., holderBinding, credentialBinding, nonce, scope, revocationRootOrListHash, statusIndex]`
- `holderBinding` should be a commitment the holder can open for the request (prevents proof theft).
- Nonce + scope + verifier contract address/chainid + expiry must be inside the proof; consume the nonce only after successful verification (or before — state reverts on failure either way; keep a single canonical nonce registry).
- Revocation: bind the credential's actual status list & index at issuance and prove non-revocation against the list root on-chain (or check the issuer-assigned `(listId,index)` by reading them from an on-chain credential record keyed by `credentialCommitment`).
- Add per-proof expiry/timestamp freshness.

---

### C-07 — "DKG / threshold signing" is simulated and state-inconsistent
**Where:** `dkg/pedersen_dkg.py`, `dkg/threshold_sign.py`, `zk/verification_server.py`, `did/vc_issuer.py:53-80`

- All 5 participants are objects inside one Python process; there is no network DKG protocol.
- The full key is reconstructed at `verification_server.py:163`; issuance calls `sign_ecdsa(subject_hash, joint_private_key)`. This is ordinary single-party ECDSA, not a threshold signature. There is no distributed signing ceremony.
- `load_dkg_state()` restores only `group_address` and `group_private_key`; participant shares are `None` after restart → `/api/dkg/refresh` crashes/asserts; `/api/status` returns blank secrets.
- `/api/dkg/refresh` updates in-memory `final_share`s but never persists them; `/api/dkg/start` has no lock and races with `refresh`; re-running `start` creates a new key while `registerGroup` in `blockchain_helper.js` skips registration because the group is already active → chain and state disagree.
- Shares and coefficients are exposed (C-02).

**Fix**
- Use an audited threshold-ECDSA implementation (GG18/GG20) or, for issuer authenticity, per-issuer signing keys in an HSM/KMS with an on-chain `IssuerRegistry`. Do a real distributed key refresh among nodes.
- Persist shares only on the holding node, encrypted at rest. Never reconstruct the joint key on any single host.
- Make DKG an explicit, idempotent, locked state machine with authenticated participants and on-chain group ID derived from the joint public key (not a hardcoded `keccak("dkg-group-1")`).

---

### C-08 — Paid features / auth can be bypassed client-side (business loophole)
**Where:** `frontend/src/App.tsx:595-863`

- Checkout (`CheckoutFlow`) collects card fields and simply calls `setTimeout(() => setStep('success'), 2000)` — no payment processor.
- Subscription auth codes (`sv-issuer-2026`, `sv-verifier-2026`, `sv-holder-2026`) are hardcoded in the bundle and generated client-side; `handleLogin` never validates `subCode`.
- All organization portals are reachable by clicking; no server checks entitlement.
- Default "card" data (`Satoshi Nakamoto`, `4242…`) is displayed/entered.

**Fix:** server-side billing (Stripe Checkout + webhooks), entitlements stored in DB, every issuer/verifier API call checks the entitlement, and remove all payment/auth logic from the client bundle. Add server-issued auth codes only as one-time, hashed, expiring values if needed.

---

## 3. High findings

### H-01 — Membership circuit under-constrained + untrusted root
`circuits/CredentialMembership.circom:19-59`: `pathIndices[i]` is never constrained to be boolean. In Circom, every witness signal must be constrained; otherwise a malicious prover can choose arbitrary field values for the selector. Add:
```circom
pathIndices[i] * (pathIndices[i] - 1) === 0;
```
Also `root` is a public input but nothing checks it equals a trusted registry root, and `leaf` is not bound to the credential/holder. The backend doesn't even implement proofType 2 in `/api/proof/generate` (`verification_server.py:449-460`). Either implement it correctly (with anchored root, credential-leaf binding, boolean constraints, and an audited Poseidon/Merkle library) or remove it.

### H-02 — Registry squatting / weak identity model
- `DIDRegistry.createDID(did, …)` (`contracts/DIDRegistry.sol:35-50`) lets **anyone** register any `did` address; controller becomes `msg.sender`, not the DID itself. Front-run/squatting is trivial. `revokeDID` deletes the record entirely (`:70-73`), so anyone can immediately re-register the address with their own controller (no tombstone).
- `RevocationRegistry.createStatusList` (`contracts/RevocationRegistry.sol:33-53`) is permissionless and the list ID is predictable (`keccak("revocation-list-1")`). An attacker can create the list first and become owner, bricking issuer operations; or create arbitrary lists used in verification.
- Fix: require authorization for DID creation (controller == `did` / EIP-712 signature / registry allowlist); keep tombstones/version counters; restrict `createStatusList` to registered issuers and derive `listId = keccak256(issuer, salt, version)`; bind issuance to a unique `(listId, index)` on-chain record.

### H-03 — DID resolution poisoning & path traversal in storage
- `did/did_resolver.py:76-88` scans raw ABI-return bytes for the first `Qm`, then reads until a zero byte. An attacker who registers a DID with a crafted `publicKey` containing `Qm<cid-of-another-document>` controls the returned "ipfs pointer", causing the resolver to return someone else's DID document (identity confusion).
- `did/ipfs_storage.py:41-48`: `os.path.join(self.cache_dir, cid)` with attacker-influenced `cid` allows `../` traversal to read arbitrary JSON files. Also `_generate_cid` produces a non-standard CID (just prepends `"Qm"` to base58 of a multihash), and reads never verify content hashes.
- Fix: ABI-decode with `eth_abi` or `web3.py`/`ethers` instead of byte scanning; validate CIDs (`base58`/CID decoder, reject path separators); resolve `os.path.realpath` stays inside cache dir; use a real IPFS/pinning gateway or encrypted object store; verify hashes on read.

### H-04 — Privacy model broken: raw PII sent to server and stored plaintext
- The "ZK Wallet" sends the whole VC (age, income, credit score, attachments) to `/api/proof/generate`; the server sees all PII. That contradicts "privacy-preserving" and creates a honeypot/regulatory risk.
- Attachment content is written to `.ipfs_mock` unencrypted with no size limit (`zk/verification_server.py:386-389`), enabling disk-fill DoS and plaintext disclosure.
- Issued VCs/DIDs aren't stored by the server beyond the mock files, so a holder loses their credential on refresh; there is no real wallet persistence/encryption.
- Fix: move proving into the holder wallet (snarkjs WASM/Web Worker, or native mobile); server should be stateless for PII. Encrypt any off-chain data at rest, cap upload sizes, never write PII to local mock files. Add data minimization, retention/deletion (GDPR right-to-erasure vs. immutable chain hashes), and consent records.

### H-05 — `ThresholdSigner` unused, malleable, centralized
- `verifyGroupSignature` (`contracts/ThresholdSigner.sol:44-56`) is never called by `ZKCredentialVerifier` or any verification path. The VC's `proof` (r/s/v) is never verified on-chain or by the server, so issuer authenticity is not enforced anywhere.
- Raw `ecrecover` without low-s enforcement, `v ∈ {27,28}` validation, or `recovered != address(0)`; signature malleability.
- `registerGroup` silently overwrites an existing group; single owner.
- Fix: use OpenZeppelin `ECDSA`/`MessageHashUtils`; integrate issuer-signature verification into VC validation (on-chain registry of issuer keys or in-circuit verification); make `registerGroup` immutable/only once per groupId or emit/update with governance; transfer ownership to multisig.

### H-06 — Credential issuance integrity bugs
`did/vc_issuer.py:13-19`: `subject = {"id": holder_did}; subject.update(attributes)` — if `attributes` contains `"id"`, it silently overwrites the holder DID. `zk/verification_server.py`:
- `credential_id=f"urn:uuid:{os.urandom(6).hex()}"` — only 48 bits (collision/guessability); use `uuid4()`/128-bit.
- Default `revocationIndex = 5` for every credential → revoking one revokes all default-index credentials; caller can pick any index including out-of-range/unowned.
- Auto-registers any supplied `holderDID` on-chain with fake key `hex("mock-public-key-for-did")` and fake CID `"QmAutoGeneratedDIDForTesting"` — pollutes registry and falsely "activates" DIDs.
- Expiry hardcoded to 1 year; no server-side signature verification or revocation/expiry check before proving.
- Fix: force `subject["id"] = holder_did` after merging attributes (or reject reserved keys); use `uuid.uuid4()`; allocate unique `(listId, index)` from a DB/contract; never auto-register holders — holders register their own DID via signed transaction; validate expiry/revocation/signature before any proof flow.

### H-07 — Backend operational security / DoS
`verification_server.py`: Flask dev server bound `0.0.0.0:5000`; no TLS, CORS policy, body-size limits, schema validation, rate limits or auth. Every prove/verify call spawns a Node subprocess (`:463, :510`) — CPU/memory exhaustion with a few concurrent requests. `check_and_deploy()` auto-deploys contracts on startup and ignores deploy failures. `verification_logs` grows without bound and returns attacker-controlled strings. Raw `stderr`/stack traces returned to clients.
**Fix:** WSGI server (gunicorn/uvicorn) behind reverse proxy with TLS, per-IP/user rate limits, request size caps, Pydantic schema validation, structured logging with secret redaction and rotation, no auto-deploy (separate migration job), move on-chain calls to a long-lived Node service or web3.py, no client-visible internal errors. Replace in-memory globals with Postgres/Redis; configure CORS allowlist.

### H-08 — Misleading product claims / false telemetry
- UI shows `Arbitrum L2 · 31337` (`App.tsx:1337`), "89,772 gas" hardcoded (`:1424`), and claims Arbitrum rollup cost savings (`:1447`); actual config is local Hardhat chainId 31337 (`hardhat.config.js`), and `zk/verification_server.py:534-541` fabricates a detailed verification log ("Verified on Arbitrum L2 rollup!") even though values are interpolated not queried. `did/ipfs_storage.py` is a local mock, not IPFS; `vc_issuer.py`'s "threshold signature" is single-party ECDSA; `StatusList2021` claim doesn't match the W3C bitstring/compression format.
- **Fix:** remove hardcoded/mock claims from UI and logs; show chainId and real receipt data from the RPC; either actually deploy to Arbitrum (testnet → mainnet) and measure real gas, or describe the project as a local prototype. Misrepresentation is a legal/trust risk.

### H-09 — Broken / misleading test suite
- `tests/unit_tests/ZKCredentialVerifier.test.js`: `updateVerifiers` called with 3 args (`:60-64`) vs 4 params (`ZKCredentialVerifier.sol:91-96`) → suite fails immediately. `publicSignals = [1]` (`:156`) fails the `>= 3` length requirement. `anyValue` (`:179`) isn't imported. Mock verifier means no real proof/verifier integration is tested.
- `l2/gas_benchmarker.js:49, 67` calls `updateVerifiers` with 3 args; `publicSignals=[1]`; benchmark uses `MockVerifier`, so the reported gas isn't real Groth16 gas.
- `tests/integration_tests/test_integration_flow.py:60-68` sends `age`/`income` at top level, but `/api/credential/issue` expects them under `customAttributes`; assertions on `credentialSubject.age` fail.
- **Fix:** repair tests to the real interfaces; add real snarkjs proof generation + on-chain verification tests; add negative tests for binding/replay/revocation bypass attempts; replace/remove fake benchmark or make it use the real verifier; add Foundry/Echidna invariants and Slither/Echidna/circomspect in CI.

---

## 4. Medium / low findings

- **M-01 UUPS hygiene** (`contracts/ZKCredentialVerifier.sol`): no `uint256[50] private __gap;` (upgrade storage safety); no `__UUPSUpgradeable_init()`; `updateVerifiers` doesn't reject zero addresses and `VerifiersUpdated` omits `creditVerifier` (`:96-101`); use OZ `ReentrancyGuardUpgradeable` instead of custom bool; ownership/upgrade is a single EOA — transfer to multisig + timelock; add pause/emergency controls. Move `MockVerifier` to `contracts/test/` so it can't be deployed accidentally in production.
- **M-02 Revocation registry**: `getStatus` reverts for unknown list (use a dedicated exists check / explicit error); no bound on `capacity` (memory allocation); add issuer/list ownership transfer or revocation; events carry no issuer; validate list id in verifier so reverts are explicit.
- **M-03 DID document semantics**: `did_create` declares `Ed25519VerificationKey2020` but uses secp256k1 addresses/keys; controller/document `id` mismatch in returned doc; use `EcdsaSecp256k1VerificationKey2019` or `JsonWebKey2020` correctly.
- **M-04 Crypto hygiene**: `sign_ecdsa` uses random `k` each call (ok) but pure-Python ladder isn't constant-time; `verify_ecdsa` compares non-constant time; prefer `coincurve`/`ecdsa`/audited libs. `feldman_vss.py` is unused dead code. `lagrange_coefficient` and DKG share verification are tested; keep tests.
- **M-05 Deployment/build**: `Dockerfile` runs as root, uses `node:22-bullseye`, `npm install` not `npm ci`, no multi-stage build, no `.dockerignore` (will copy `.env`, node_modules, artifacts). `docker-compose.yml` runs dev servers, mounts source, no healthchecks/restart policies; `frontend` service runs `npm run dev` in `/app` where root `package.json` has no `dev` script and frontend deps are never installed → broken. Hardhat readiness isn't awaited before `check_and_deploy` runs. `requirements.txt` uses unpinned lower bounds; README claims Python >= 3.14 while Docker installs Debian's `python3`. `hardhat.config.js` has no networks/secrets config for testnet/mainnet.
- **M-06 Repo hygiene**: root `patch_*.py`, `rewrite_flow.py`, `fix_*.py`, `apply_*.py`, `clean_enterprise.py`, `remove_emojis.py` are one-off code-rewrite scripts (some embed old passwords); `frontend/*.txt` (`view_files.txt` ~199 KB, `reconstructed.txt`, `extracted.txt`, `issuer_block.txt`), `App.backup.txt`, `fix.cjs`, `strip-bg.cjs` are stale dumps; `frontend/README.md` is the Vite template; no `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, CI, `.env.example`, or deployment runbook. Remove all of these from the repo (and consider rotating anything previously committed — git history is not cleaned by deleting files).
- **M-07 Low**: `verification_logs` unbounded memory; `verification_server.py` doesn't check `check_and_deploy` subprocess exit code; `proof_verify` trusts `solidityProof` structure (KeyError → 500); `get_status`/`dkg_start` read/write shared globals without locks; `/api/proof/verify` returns HTTP 200 with `status: failed` (use 4xx/409); CORS disabled (implicitly SameSite via Vite proxy but no explicit policy); no security headers/CSP on frontend; `App.tsx` 131 KB monolith with `// @ts-nocheck` hides type errors; UI defaults contain sample/fake DIDs and personal attributes; frontend not using real wallet signing; no accessibility checks.

---

## 5. Target architecture (recommended)

```
┌──────────────────┐        ┌──────────────────────────────┐
│ Holder Wallet    │        │ Issuer Service (KMS/HSM or   │
│ (mobile/web)     │◄──VC──►│ threshold signing nodes)     │
│ - stores VC       │        │ - authenticates issuer        │
│ - verifies sig    │        │ - allocates status index      │
│ - PROVES locally  │        │ - signs VC + anchors on-chain │
│   in Web Worker   │        └──────────────┬───────────────┘
└────────┬─────────┘                       │
         │ proof (bound to holder, nonce,   │ register issuer key,
         │ scope, credential, revocation)   │ credential status
         ▼                                  ▼
┌──────────────────┐        ┌──────────────────────────────┐
│ Verifier /       │───────►│ Smart Contracts (L2)         │
│ Relying Party    │ verify │ DIDRegistry · IssuerRegistry │
│ - defines policy │ on-chain│ RevocationRegistry ·        │
│ - checks nonce/  │        │ ZKCredentialVerifier (UUPS,  │
│   expiry         │        │ multisig+timelock, paused)   │
└──────────────────┘        └──────────────────────────────┘
         │                                  ▲
         └────── relayer (auth, rate-limit) ┘  ← no hot wallet key in app code
Off-chain: Postgres (sessions, issuer/entitlement records), Redis (nonce/rate-limit),
KMS/HSM (keys), object storage (encrypted, content-addressed).
```

Key principles:
1. The issuer's private key never exists whole on any server. Use per-issuer keys in HSM/KMS, or a real threshold-ECDSA cluster.
2. Proofs are generated on the holder's device and are cryptographically bound to holder + credential + nonce + scope + revocation state.
3. The backend is stateless for PII and holds no master key.
4. On-chain is the source of truth for registries; contracts are owned by a multisig + timelock and are pausable.
5. Prefer standards: W3C DID/VC 2.0, SD-JWT VC or BBS+ / AnonCreds for selective disclosure instead of hand-rolled per-attribute Groth16 circuits. If Circom/Groth16 is kept, use audited circuit libraries and a proper ceremony.

**Standard-based alternative to consider before rebuilding the circuits:** BBS+ VCs (selective disclosure + holder binding + revocation via status list) or AnonCreds already provide signature-verified predicates (age/income/credit) via audited implementations. That removes the custom circuit, trusted-setup, and in-circuit signature risk in one step, and is more interoperable.

---

## 6. Prioritized remediation plan

### P0 — Stop-ship blockers (do first, days)
1. Delete/rotate all secrets and compromised artifacts: the hardcoded wallet key, `sv-*-2026` codes, all `*.zkey`, `*.ptau`, `*_verification_key.json`, generated verifiers. Abandon any deployment that used them.
2. Remove secret leakage from API responses and `dkg_state.json`; never persist or return shares/private keys; disable/delete `/api/proof/generate` and `/api/dkg/*` in public deployments until properly redesigned.
3. Add authentication + per-route authorization; remove all API access from unauthenticated clients; put the API behind TLS/reverse proxy with rate limits and request-size caps.
4. Remove the fake claims (Arbitrum/gas/threshold/IPFS) from UI and logs; replace with real chain/receipt data or "local prototype" wording.
5. Remove all hardcoded/fake payment and login logic; if monetizing, add real Stripe Checkout with server-side webhook entitlement checks.

### P1 — Core protocol fixes (weeks)
6. Redo the trusted setup with a verified public Powers-of-Tau + multi-party circuit ceremony on Linux CI; verify vkey/zkey hashes; pin `circom`/`snarkjs`.
7. Redesign credential/proof format (BBS+/AnonCreds/SD-JWT recommended, or hardened Circom): prove issuer signature, bind holder/credential/nonce/scope/expiry/revocation; make all binding fields public inputs and enforce them in `ZKCredentialVerifier`; constrain all signals; add nullifiers and domain separation.
8. Move proving to the holder wallet (Web Worker/native); server never receives raw VC or PII.
9. Replace simulated DKG/signing with audited threshold ECDSA or HSM/KMS-held per-issuer keys; introduce an on-chain `IssuerRegistry`; integrate issuer-signature verification into VC validation.
10. Harden contracts: DID ownership + tombstones, permissioned status lists + unique index allocation, `ThresholdSigner` with OZ ECDSA, UUPS storage gap/init, zero-address checks, multisig + timelock ownership, pause, events; move mocks to test folder; fix the full test suite and add abuse-case tests.
11. Fix DID resolver ABI decoding and IPFS/CID validation; replace mock IPFS with encrypted object storage (or real IPFS with encryption); cap upload sizes.

### P2 — Production hardening (weeks)
12. Replace global Flask state with Postgres/Redis; run gunicorn/uvicorn behind nginx/Caddy; add schema validation (Pydantic), structured logging/redaction, metrics, alerts, backups.
13. Harden containers/CI: multi-stage non-root Dockerfiles, `.dockerignore`, `npm ci`, pinned dependencies/hashes, healthchecks, fixed Compose for local dev only; CI runs lint/typecheck/unit/integration/contract tests, `circomspect`, `slither`, `npm audit`/`pip-audit`, `gitleaks`, container scan (Trivy), SBOM, image signing.
14. Frontend: remove `@ts-nocheck`, split the monolith, integrate real wallet (wagmi/viem/RainbowKit) + SIWE, real auth flows, CSP/security headers, honest data, remove stale dumps/backup files, remove scratch patch scripts, add LICENSE/SECURITY.md/CONTRIBUTING.md/.env.example.
15. External review before launch: ZK circuit audit, smart-contract audit, web app penetration test. Launch a bug bounty.

### P3 — Real-world deployment & operations
16. Deploy to Arbitrum Sepolia first. Verify contracts on Arbiscan; run end-to-end tests with real proofs from the holder wallet; load/DoS test; measure real gas and update UI from real receipts.
17. Upgrade ownership to a 3/5 multisig + 48h timelock. Set up monitoring (Tatum/Alchemy webhooks, Prometheus/Grafana, Sentry), incident response, key rotation, and disaster recovery.
18. Mainnet: security review sign-off, kill-switch/pause runbook, legal review (GDPR/data minimization/right to erasure, eIDAS/EU DI if applicable, AML/KYC obligations for finance portals), terms/privacy policy, issuer contracts. Start with a limited pilot issuer and non-regulated credentials.
19. Ongoing: dependency patching SLAs, quarterly access reviews, annual re-audit and re-ceremony for any circuit changes.

---

## 7. Concrete patch sketches

### 7.1 Harden the membership circuit (immediate)
```circom
for (var i = 0; i < levels; i++) {
    pathIndices[i] * (pathIndices[i] - 1) === 0;   // must be 0 or 1
    ...
}
```
…and anchor `root` to an on-chain trusted root; bind `leaf` to the credential commitment. Still requires full redesign for holder binding.

### 7.2 Bind proof signals in the contract (pattern)
```solidity
// publicSignals layout (example):
// [0]=isValid, [1..k]=policy params, [k+1]=holderBinding,
// [k+2]=credentialBinding, [k+3]=nonce, [k+4]=scope, [k+5]=revocationHash
function verifyCredentialProof(
    uint8 proofType,
    uint[2] calldata a, uint[2][2] calldata b, uint[2] calldata c,
    uint[] calldata publicSignals,
    address holderDID,
    bytes32 credentialHash,
    bytes32 nonce,
    bytes32 scope,
    bytes32 revocationHash
) external nonReentrant returns (bool) {
    require(!_usedNonces[nonce], "nonce used");
    require(IDIDRegistry(didRegistry).isDIDActive(holderDID), "inactive DID");
    require(publicSignals[1] == uint256(uint160(holderDID)), "holder mismatch");
    require(publicSignals[2] == uint256(credentialHash), "credential mismatch");
    require(publicSignals[3] == uint256(nonce), "nonce mismatch");
    require(publicSignals[4] == uint256(scope), "scope mismatch");
    require(publicSignals[5] == uint256(revocationHash), "revocation mismatch");
    // ... verify via the fixed target verifier with the exact expected public input vector ...
    _usedNonces[nonce] = true; // state reverts if anything below fails
    require(verified, "invalid proof");
    emit CredentialVerified(holderDID, credentialHash, proofType, block.timestamp);
    return true;
}
```
(Exact indices depend on the redesigned circuits; enforce exact length, not `>=`.)

### 7.3 `updateVerifiers` + UUPS fixes
```solidity
import "@openzeppelin/contracts-upgradeable/utils/ReentrancyGuardUpgradeable.sol";

uint256[50] private __gap;

function initialize(...) external initializer {
    __Ownable_init(msg.sender);
    __UUPSUpgradeable_init();
    __ReentrancyGuardUpgradeable_init();
    require(didRegistryAddress != address(0) && ... , "zero address");
    ...
}

function updateVerifiers(address ageVerifier, address incomeVerifier,
    address membershipVerifier, address creditVerifier) external onlyOwner {
    require(ageVerifier != address(0) && incomeVerifier != address(0) &&
            membershipVerifier != address(0) && creditVerifier != address(0), "zero verifier");
    verifierAge = ageVerifier; verifierIncome = incomeVerifier;
    verifierMembership = membershipVerifier; verifierCredit = creditVerifier;
    emit VerifiersUpdated(ageVerifier, incomeVerifier, membershipVerifier, creditVerifier);
}
```
Use `ReentrancyGuardUpgradeable.nonReentrant`; transfer ownership to multisig+timelock; add `PausableUpgradeable` + admin pause. Remove `MockVerifier` from production contracts.

### 7.4 DID registry ownership
```solidity
function createDID(address did, bytes calldata publicKey, string calldata ipfsPointer) external {
    require(did == msg.sender, "DIDRegistry: not DID owner"); // or verify EIP-712 grant
    require(!_revoked[did], "DIDRegistry: DID revoked");
    require(_registry[did].controller == address(0), "DIDRegistry: exists");
    _registry[did] = DIDDocument(msg.sender, publicKey, ipfsPointer, block.timestamp);
    emit DIDCreated(did, msg.sender, ipfsPointer);
}
function revokeDID(address did) external onlyController(did) {
    delete _registry[did];
    _revoked[did] = true;             // tombstone prevents re-registration
    emit DIDRevoked(did);
}
```
(If controllers differ from DID addresses, verify an EIP-712 authorization signed by `did`.)

### 7.5 DID resolver: decode properly, never scan bytes
```python
from eth_abi import decode
from web3 import Web3
raw = Web3.to_bytes(hexstr=res["result"])
controller, public_key, ipfs_ptr, updated = decode(
    ["address", "bytes", "string", "uint256"], raw
)
```
And in `IPFSStorage`: validate the CID matches `^Qm[1-9A-HJ-NP-Za-km-z]{44}$` (or use a CID library), reject path separators, and assert `os.path.realpath(path).startswith(os.path.realpath(cache_dir) + os.sep)`.

### 7.6 Backend secrets/config skeleton
```python
import os
RPC_URL = os.environ["RPC_URL"]                 # required, no default
CHAIN_ID = int(os.environ.get("CHAIN_ID", "421614"))
SIGNER_KEY = os.environ["SIGNER_KEY"]           # or KMS signer handle; never log
STATUS_LIST_ID = os.environ.get("STATUS_LIST_ID")
# No deploy at startup; run scripts/deploy.js in a separate controlled job.
```
Also: `app.run` only for local dev; production: `gunicorn -w 2 -b 127.0.0.1:5000 wsgi:app` behind nginx with TLS, HSTS, CORS allowlist, `MAX_CONTENT_LENGTH`, `flask-limiter`, Pydantic input models, JSON logging with redaction.

### 7.7 Trusted setup (replace immediately)
```bash
# Use a verified public Powers of Tau (check transcript/hash from the source)
snarkjs powersoftau verify pot17_final.ptau
# Multi-party circuit ceremony (repeat with 3+ independent contributors, fresh CSPRNG entropy)
snarkjs groth16 setup circuit.r1cs pot17_final.ptau circuit_0000.zkey
snarkjs zkey contribute circuit_0000.zkey circuit_0001.zkey --name="Contributor 1" -e="$(openssl rand -hex 32)"
snarkjs zkey contribute circuit_0001.zkey circuit_final.zkey --name="Contributor 2" -e="$(openssl rand -hex 32)"
snarkjs zkey verify circuit.r1cs pot17_final.ptau circuit_final.zkey
snarkjs zkey export verificationkey circuit_final.zkey verification_key.json
snarkjs zkey export solidityverifier circuit_final.zkey Verifier.sol
```
Never hardcode entropy; record contribution hashes; pin artifacts by SHA-256 in deploy scripts.

### 7.8 Docker / Compose hardening
- Multi-stage Dockerfiles: Node build → `node:22-bookworm-slim` runtime (non-root `USER node`); Python `python:3.12-slim` + gunicorn, non-root user; `.dockerignore` excluding `node_modules`, `.env*`, `.ipfs_mock`, `artifacts`, `.git`, `frontend/dist`, scratch files.
- Compose only for local dev; add healthchecks (`pg_isready`, RPC `eth_chainId` wait loop), no host source mounts in prod, separate frontend service with `working_dir: /app/frontend` and its own install/build stage, `npm ci`, `pip install --require-hashes -r requirements.lock`.
- Production: managed Postgres + Redis, object storage, secrets manager, container registry with signed images, orchestration (ECS/K8s/Fly/Render), backups, WAF.

---

## 8. Shipping checklist (definition of done)

- [ ] All P0/P1 items closed and verified by tests
- [ ] New trusted setup ceremony completed, transcript verified, vkey hash anchored in CI
- [ ] Circuit audit + smart-contract audit + pen-test reports with all critical/high issues fixed
- [ ] No secrets in source, git history, frontend bundle, or logs (`gitleaks` clean)
- [ ] AuthN/AuthZ on every endpoint; RBAC verified by tests; rate limits & size caps configured
- [ ] Proofs bound to holder/credential/nonce/scope/revocation/expiry; replay + revocation bypass tests fail safely
- [ ] Issuer keys in HSM/KMS or real threshold cluster; no full key on any server
- [ ] Real billing (Stripe) + server-side entitlements if paid tiers ship
- [ ] Contracts deployed & verified on Arbitrum Sepolia, then production chain; owned by multisig+timelock; pause runbook
- [ ] Real gas/chain data in UI (no hardcoded claims)
- [ ] CI green: lint, typecheck, unit, integration, contract tests, `circomspect`, `slither`, `npm audit`/`pip-audit`, Trivy, SBOM
- [ ] Monitoring/alerting/backups/DR runbook; on-call and incident response defined
- [ ] Privacy policy, data-retention/deletion flows, license, SECURITY.md, deployment runbook
- [ ] Pilot with limited issuer and non-regulated credentials before general availability

---

## 9. Appendix — quick command reference

```bash
# Reproduce current broken state checks (local)
python -m pytest dkg/tests/test_dkg.py -q          # 4 passed (only pure DKG math)
npx hardhat compile
npx hardhat test                                   # fails: updateVerifiers arity, signals length, anyValue

# Recommended CI gate set
npm ci && npx hardhat compile && npx hardhat test && npx hardhat coverage
cd frontend && npm ci && npm run lint && npm run build
pip install --require-hashes -r requirements.lock && pytest
gitleaks detect --no-git --redact
slither . --config-file slither.config.json
circomspect circuits/*.circom
trivy fs .
```

---

## 10. Remediation status (this revision)

Fixed in code:
- C-02/C-04/C-05: API bearer auth required on all /api routes (except /api/health), secret
  leakage removed from /api/status and /api/dkg/* responses, signer key/RPC moved to env,
  hardcoded frontend credentials/auth codes and simulated login/payment removed.
- C-06 (service-layer): proof sessions are server-issued, bound to holder/credential/proof-type/
  revocation slot, single-use and expiring; client cannot override revocation params or holder.
- C-01/H-06: /api/proof/generate now verifies issuer DID, expiry and ECDSA signature over the
  canonical credential subject, validates attribute allowlists/types/bounds and uses 128-bit UUIDs;
  reserved 'id' cannot be overwritten; DKG state encrypted at rest (AES-256-GCM) if
  STATE_ENCRYPTION_KEY is set; no legacy plaintext persistence.
- C-07 (partial): DKG state machine locked, idempotent, refresh persists encrypted state, no share
  leakage. Still a single-process simulation � production requires real distributed nodes.
- C-08: fake checkout removed; honest UI/log messaging replaces Arbitrum/gas claims.
- H-01: pathIndices boolean constraint added to CredentialMembership.circom (circuits must be
  rebuilt/re-ceremonied). H-02: DID self-registration + tombstones, owner-only bounded status
  lists. H-03: strict ABI decoding, CID validation/path-traversal protection. H-05: OZ ECDSA low-s
  tryRecover in ThresholdSigner. M-01: UUPS storage gap/init, OZ ReentrancyGuard, zero checks,
  complete event, exact signal lengths. M-02/M-03: hardened Docker/Compose, .dockerignore/env
  example, setup script uses CSPRNG + Linux circom + zkey verify, scratch files removed.
- Tests: unit tests fixed for arity/signals/mock selectors; integration test updated for auth,
  nested attributes, single-use proof sessions.

Still required before real-world launch (cannot be completed in source only):
1. Re-run circuit compile + multi-party trusted setup; current zkeys/ptau are compromised and must
   be replaced and verified before any production deployment.
2. Real distributed DKG / threshold-ECDSA nodes or KMS/HSM custody; current 5 participants are
   simulated in one process and the server still reconstructs the joint key to sign.
3. Full cryptographic binding of holder/credential/nonce/revocation inside the ZK circuits
   (requires circuit redesign and new verifier contracts); current binding is enforced at the API
   layer and exact-signal checks on-chain.
4. Per-user/role authN/authZ (OIDC/SIWE + gateway), rate limiting/WAF, real Stripe billing,
   Postgres/Redis persistence, external audits and mainnet deployment runbook (�6-�8).


### 10.1 Verification run (local, 2026-12-18)

Executed after the fixes:
- `python -m pytest dkg/tests/test_dkg.py -q` -> **4 passed**
- `npx hardhat compile` -> **31 Solidity files compiled successfully**
- `npx hardhat test` -> **14 passing** (includes squatting, tombstone and
  status-list permission regression tests; `hardhat.config.js` now points at
  `./tests/unit_tests`)
- End-to-end Python integration flow against a live local Hardhat node ->
  **1 passed**: real DKG simulation, proactive refresh, DID create/resolve,
  VC issue, real snarkjs Groth16 age proof, real on-chain verification through
  UUPS proxy, nonce single-use replay rejection
- `cd frontend && npm ci && npm run build` -> **TypeScript + Vite build passed**

Notes from execution:
- `ReentrancyGuardUpgradeable` was removed in the installed OpenZeppelin
  upgradeable package (5.6.1); the contract now uses the namespaced stateless
  `ReentrancyGuard` from `@openzeppelin/contracts`, which is safe with UUPS.
  `__UUPSUpgradeable_init()` was likewise removed (no longer present in OZ 5.6).
- Revocation indices are now allocated monotonically by the server (persisted in
  the encrypted state when `STATE_ENCRYPTION_KEY` is configured) instead of
  every credential defaulting to index 5; explicitly requested duplicate indices
  are rejected with HTTP 409.
- Snarkjs returns public signals as decimal strings; the server normalizes them
  to integers and rejects proofs whose valid flag (`publicSignals[0]`) is not 1.

### 10.2 Honest remaining blockers before real-world launch

The application code is now hardened for a local demo/staging pilot, but the
following are architecture/infrastructure/ceremony work that cannot be fully
solved by editing this repo alone:
1. **Trusted setup** - delete committed `circuits/*.zkey`, `circuits/*.ptau`,
   `*_verification_key.json` and generated verifiers; run a verified public
   Powers-of-Tau + multi-party circuit ceremony (>=3 independent contributors)
   and anchor the verification-key hash. Current artifacts still derive from the
   old deterministic script.
2. **Credential/proof binding inside the ZK circuit** - the API now binds proof
   sessions to holder/credential/revocation/type and enforces exact public
   signal lengths, and verifies the VC ECDSA signature server-side. For trustless
   production the holder should generate proofs in their own wallet and the
   circuit must verify the issuer signature and expose holder/credential/nonce/
   scope/revocation/expiry as bound public inputs.
3. **Real distributed key custody** - the 5 DKG participants are still
   simulated in one Python process and the server still holds the reconstructed
   group key in memory to sign. Use independent authenticated DKG nodes or an
   audited threshold-ECDSA library, or per-issuer keys in KMS/HSM. The server
   also only registers a DID when it equals the configured signer address (demo
   limitation); holders should submit their own DID transactions from their
   wallet.
4. **Production authentication/authorization** - one shared bearer token gates
   the API (never shipped to the browser; Vite dev proxy injects it). Replace
   with per-user OIDC/SIWE sessions and RBAC, WAF/rate limiting and a TLS
   reverse proxy. The storage layer now has PostgreSQL, Redis, MinIO, Vault,
   RabbitMQ worker and chain indexer adapters plus a Compose stack, but the DKG
   ceremony state is still single-process (gunicorn runs one worker) and the
   external services have not been load/HA-tested; production must use managed
   instances, backups and monitor them. Native dev without these env vars still
   falls back to SQLite/in-memory/local files.
5. **Attachments privacy** - attachments and DID documents go to MinIO/S3
   private buckets when configured (local `.ipfs_mock` fallback for native
   dev), but the object bytes are not application-encrypted and access control
   relies on private buckets/credentials. Production needs per-holder
   encryption, key rotation and object lifecycle/retention policies. This is
   still not a real IPFS network.
6. **External reviews** - circuit audit, smart-contract audit, web pen-test,
   multisig + timelock ownership, monitoring/incident response, and
   legal/privacy review before mainnet/real identity data.
