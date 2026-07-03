const fs = require('fs');
const path = require('path');
const snarkjs = require('snarkjs');

const CIRCUITS_DIR = path.resolve(__dirname, '../circuits');

async function main() {
    const args = process.argv.slice(2);
    if (args.length < 2) {
        console.error(JSON.stringify({ status: "error", message: "Usage: node prover_helper.js <proofType> <inputsJson>" }));
        process.exit(1);
    }

    const proofType = parseInt(args[0], 10);
    const inputs = JSON.parse(args[1]);

    let wasmPath, zkeyPath;
    if (proofType === 0) {
        wasmPath = path.join(CIRCUITS_DIR, 'AgeRangeProof_js', 'AgeRangeProof.wasm');
        zkeyPath = path.join(CIRCUITS_DIR, 'AgeRangeProof_final.zkey');
    } else if (proofType === 1) {
        wasmPath = path.join(CIRCUITS_DIR, 'IncomeThresholdProof_js', 'IncomeThresholdProof.wasm');
        zkeyPath = path.join(CIRCUITS_DIR, 'IncomeThresholdProof_final.zkey');
    } else if (proofType === 2) {
        wasmPath = path.join(CIRCUITS_DIR, 'CredentialMembership_js', 'CredentialMembership.wasm');
        zkeyPath = path.join(CIRCUITS_DIR, 'CredentialMembership_final.zkey');
    } else if (proofType === 3) {
        wasmPath = path.join(CIRCUITS_DIR, 'CreditScoreProof_js', 'CreditScoreProof.wasm');
        zkeyPath = path.join(CIRCUITS_DIR, 'CreditScoreProof_final.zkey');
    } else {
        console.error(JSON.stringify({ status: "error", message: `Invalid proof type: ${proofType}` }));
        process.exit(1);
    }

    if (!fs.existsSync(wasmPath) || !fs.existsSync(zkeyPath)) {
        console.error(JSON.stringify({ status: "error", message: `Circuit compiled files not found. Wasm: ${wasmPath}, Zkey: ${zkeyPath}` }));
        process.exit(1);
    }

    try {
        const { proof, publicSignals } = await snarkjs.groth16.fullProve(inputs, wasmPath, zkeyPath);
        
        // Format for Solidity Verifier
        const a = [proof.pi_a[0], proof.pi_a[1]];
        const b = [
            [proof.pi_b[0][1], proof.pi_b[0][0]],
            [proof.pi_b[1][1], proof.pi_b[1][0]]
        ];
        const c = [proof.pi_c[0], proof.pi_c[1]];

        console.log(JSON.stringify({
            status: "success",
            proof,
            publicSignals,
            solidityProof: { a, b, c }
        }));
        
        // Explicitly exit process because snarkjs can keep event loop open
        process.exit(0);
    } catch (error) {
        console.error(JSON.stringify({ status: "error", message: error.message, stack: error.stack }));
        process.exit(1);
    }
}

main();
