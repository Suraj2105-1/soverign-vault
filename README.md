# Sovereign Vault

Privacy-preserving decentralized identity (DID/VC) demo with Groth16 zero-knowledge proofs,
Pedersen DKG simulation, and on-chain verification on EVM.

> **Important:** the DKG and threshold signing in this repo are a **single-process simulation**.
> For production, run the DKG/threshold protocol across independent authenticated nodes or use
> an audited threshold-ECDSA library with keys in KMS/HSM. See `SECURITY_AUDIT.md` for the full
> production roadmap. Also regenerate `circuits/*.zkey` with a real multi-party trusted setup
> before proving anything security-critical (see "Trusted setup" below).

## Project structure

| Path | Purpose |
|------|---------|
| `frontend/` | Vite + React UI (wallets/issuer/verifier portals) |
| `zk/verification_server.py` | Flask API: DKG ceremony, DID/VC issuance, proof generation/verification, auth, encrypted state at rest |
| `zk/blockchain_helper.js` | Node signer helper (env-driven RPC + signer key) |
| `zk/prover_helper.js` | snarkjs Groth16 prover wrapper |
| `contracts/` | Solidity: DIDRegistry, RevocationRegistry, ThresholdSigner, ZKCredentialVerifier (UUPS), snarkjs verifiers |
| `dkg/` | Pedersen DKG, proactive refresh, Feldman VSS, threshold signing math (pure Python) |
| `did/` | W3C DID/VC issuer, DID resolver, content-addressed metadata store |
| `circuits/` | Circom circuits for AgeRange, IncomeThreshold, CreditScore, CredentialMembership |
| `tests/` | Hardhat unit tests + Python integration flow |
| `SECURITY_AUDIT.md` | Audit findings, fixes applied and remaining production hardening checklist |

## How it works (simple version)

1. **DKG ceremony**: 5 participants each create a random polynomial and publish commitments
   (`C_j = a_j * G`). They exchange one share per participant and verify each share against the
   commitments (Feldman VSS). Each participant sums its shares → `final_share`. The joint public
   key is the sum of everyone's first commitment; the joint Ethereum address is derived from it.
   In this repo all 5 participants are simulated in one process; in production they must be
   independent nodes so no single server ever holds the full key.
2. **DID creation**: a user registers `did:ethr:<their address>` on `DIDRegistry`.
   Only the DID address itself may register, and a revoked DID leaves a tombstone so it cannot be
   re-registered by someone else. The DID document (public key + metadata CID) is stored in the
   content-addressed store.
3. **Credential issuance**: the issuer signs the canonical JSON of the credential subject with the
   group key. The VC contains issuer DID, subject (holder + attributes), expiry, status list id/index
   and ECDSA `proof {r,s,v}`. The revocation slot is initialized on-chain via `RevocationRegistry`
   (status list creation is owner-restricted; capacity capped). Revocation indices are allocated
   uniquely per credential and persisted in the encrypted state file when `STATE_ENCRYPTION_KEY` is set.
4. **Proof generation**: the backend first verifies the VC (issuer = this group, not expired,
   ECDSA signature valid, attributes valid), runs snarkjs Groth16 in a helper process with strict
   input bounds, and returns `{proof, publicSignals, nonce}`. The nonce is stored server-side in an
   expiring proof session bound to holder DID, credential hash, proof type and revocation slot.
5. **On-chain verification**: `POST /api/proof/verify` consumes the proof session (single use),
   then calls `ZKCredentialVerifier.verifyCredentialProof` via the signer helper. The contract checks
   nonce unused, holder DID active, revocation status false, exact public-signal lengths, runs the
   correct Groth16 verifier via `staticcall`, checks `publicSignals[0] == 1`, and emits
   `CredentialVerified`. The API returns only truthful receipt data (tx hash, block, gas); no
   fabricated L2 claims.
6. **Revocation**: the issuer sets a credential's status bit in `RevocationRegistry`; future
   verifications fail on-chain with "credential has been revoked".
7. **Proactive refresh**: each participant contributes a zero-constant update polynomial; shares
   change while the joint public key/address stays the same (checked by reconstruction assertion).

### Security controls implemented in this revision

- `API_AUTH_TOKEN` bearer auth required on every `/api/*` route except `/api/health`; the Vite dev
  proxy injects the header server-side so the token is never bundled in the frontend.
- 1 MiB request cap, attribute allowlist/validation, 100 KB attachment cap, integer bounds checks,
  regex validation for addresses/DIDs/nonces/CIDs, strict ABI decoding in DID resolution,
  CID path-traversal protection, content-addressed CIDv0 generation.
- DKG state encrypted at rest with AES-256-GCM using `STATE_ENCRYPTION_KEY` (0600 file); API never
  returns shares/coefficients/private keys; secret fields in API responses are always empty.
- Signer key and RPC URL come from env (`SIGNER_KEY`, `RPC_URL`); no key literals in source.
- No hardcoded frontend credentials/auth codes; fake checkout and simulated MetaMask login removed;
  misleading Arbitrum/gas claims removed from UI and logs.
- Contracts: DID self-registration + tombstones, owner-only bounded status lists, low-s/v-safe OZ
  ECDSA in ThresholdSigner, UUPS storage gap + `__UUPSUpgradeable_init`, OZ reentrancy guard,
  zero-address checks, exact public-signal lengths, complete event emission, `MockVerifier` with the
  exact overloaded selectors.
- Circuit: `CredentialMembership` now constrains `pathIndices` to booleans.

## Local run

Requirements: Node >= 22, Python >= 3.10, npm.

```bash
cp .env.example .env
# 1. Start local Hardhat node — copy the printed account #0 private key into SIGNER_KEY in .env
npx hardhat node

# 2. In another terminal: compile contracts, deploy manually (AUTO_DEPLOY=0) or let server do it
npx hardhat compile
# The server will deploy on startup only when AUTO_DEPLOY=1; for local demo set AUTO_DEPLOY=1.
# Fill API_AUTH_TOKEN and STATE_ENCRYPTION_KEY in .env (openssl rand -hex 32)
pip install -r requirements.txt
python zk/verification_server.py

# 3. Frontend (dev proxy injects Authorization header from root .env)
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The default demo holder address is Hardhat account #0
(`0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`), which is also the signer when you used account #0.
Register that DID first (DID Registry), then issue a credential, then prove/verify.

### Docker (local stack)

```bash
cp .env.example .env   # fill SIGNER_KEY (Hardhat #0), API_AUTH_TOKEN, STATE_ENCRYPTION_KEY
docker compose up --build
```

Compose compiles contracts before starting Hardhat, waits for healthchecks, runs the API with
gunicorn (single worker to keep in-memory DKG state consistent), and runs the Vite dev server with
the server-side auth header injection. Production behind nginx/Caddy with TLS: run `npm run build`
and serve `frontend/dist`, proxy `/api` to `127.0.0.1:5000` and inject the bearer token there.

## Tests

```bash
python -m pytest dkg/tests/test_dkg.py -q     # pure DKG math tests (4 passing)
npx hardhat test                              # contract tests (14 passing, requires npm ci)
cd frontend && npm ci && npm run build        # frontend typecheck + production build
API_AUTH_TOKEN=... TEST_BASE_URL=http://127.0.0.1:5000 python -m pytest tests/integration_tests -q
```

The integration test expects a running local Hardhat node, the API server with
`SIGNER_KEY` set to Hardhat account #0 for the demo, and the compiled circuits.

## Trusted setup (MUST be redone before production)

The committed `circuits/*.zkey` and `circuits/*.ptau` were generated with deterministic entropy in
the original script and must be treated as compromised. `zk/setup_trusted.js` now uses CSPRNG
entropy from `crypto.randomBytes` (or `CEREMONY_ENTROPY_*` env vars) and verifies the ptau/zkey, but
a real launch needs:

1. a verified public Powers-of-Tau (e.g. Hermez/Polygon) + `snarkjs powersoftau verify`,
2. a multi-party circuit ceremony with at least 3 independent contributors (separate machines),
3. `snarkjs zkey verify` and anchoring the resulting verification-key hash in CI/deployment records,
4. Linux `circom` (set `CIRCOM_BIN`); the old Windows `bin/circom.exe` path is gone.

## Production checklist

See `SECURITY_AUDIT.md` §6–§8. Minimum before public launch: external ZK circuit audit, smart
contract audit, web pen-test, real threshold/HSM key custody, multisig + timelock ownership, real
billing (Stripe) if paid tiers ship, monitoring/backups/incident response, and legal/privacy review.
