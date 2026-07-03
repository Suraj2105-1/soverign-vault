# Sovereign Vault

Sovereign Vault is a Privacy-Preserving Decentralized Identity Verification Framework.

## Project Structure

- **frontend/**: The Vite React application for the user interface.
- **zk/**: Zero-Knowledge proof generation and verification server (Python/Flask).
- **contracts/**: Smart contracts for decentralized identity and DKG.
- **dkg/**: Distributed Key Generation logic.
- **did/**: Decentralized Identifier utilities and IPFS storage mocking.
- **circuits/**: Circom circuits for zero-knowledge proofs.

## How to Run locally

This project can be run natively or using Docker. 
For native execution, make sure you have Node (>= 22) and Python (>= 3.14) installed.

### 1. Hardhat Node
```bash
npx hardhat node
```

### 2. Python Backend (DKG and Verification Server)
```bash
pip install -r requirements.txt
python zk/verification_server.py
```

### 3. Frontend Dev Server
```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at http://localhost:5173
