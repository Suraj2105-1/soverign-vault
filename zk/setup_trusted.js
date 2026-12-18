const { execSync } = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const circomBin = process.env.CIRCOM_BIN || "circom";

function log(msg) {
  console.log(`[TRUSTED SETUP] ${msg}`);
}

function run(cmd) {
  log(`Running: ${cmd}`);
  execSync(cmd, { stdio: "inherit" });
}

async function main() {
  const rootDir = path.resolve(__dirname, "..");
  const circuitsDir = path.join(rootDir, "circuits");
  const contractsDir = path.join(rootDir, "contracts");
  const ptauPath = path.join(circuitsDir, "pot12_final.ptau");
  const tempPtau0 = path.join(circuitsDir, "pot12_0000.ptau");
  const tempPtau1 = path.join(circuitsDir, "pot12_0001.ptau");

  // 1. Check/Generate Powers of Tau (pot12)
  if (!fs.existsSync(ptauPath)) {
    log("Powers of Tau file not found. Generating a new one locally (size 12)...");
    log("WARNING: for production use a verified public Powers-of-Tau and a multi-party ceremony.");
    
    const entropy1 = process.env.CEREMONY_ENTROPY_1 || crypto.randomBytes(32).toString("hex");
    const entropy2 = process.env.CEREMONY_ENTROPY_2 || crypto.randomBytes(32).toString("hex");
    run(`npx snarkjs powersoftau new bn128 12 "${tempPtau0}"`);
    run(`npx snarkjs powersoftau contribute "${tempPtau0}" "${tempPtau1}" --name="Contributor 1" -v -e="${entropy1}"`);
    run(`npx snarkjs powersoftau contribute "${tempPtau1}" "${tempPtau0}" --name="Contributor 2" -v -e="${entropy2}"`);
    run(`npx snarkjs powersoftau prepare phase2 "${tempPtau0}" "${ptauPath}" -v`);
    run(`npx snarkjs powersoftau verify "${ptauPath}"`);
    fs.unlinkSync(tempPtau0);
    fs.unlinkSync(tempPtau1);
    log("Powers of Tau generation complete. Publish the contribution transcript hashes.");
  } else {
    log("Powers of Tau file found. Verifying...");
    run(`npx snarkjs powersoftau verify "${ptauPath}"`);
  }

  const circuits = [
    { name: "AgeRangeProof", contract: "AgeRangeVerifier" },
    { name: "IncomeThresholdProof", contract: "IncomeThresholdVerifier" },
    { name: "CredentialMembership", contract: "CredentialMembershipVerifier" },
    { name: "CreditScoreProof", contract: "CreditScoreVerifier" }
  ];

  for (const c of circuits) {
    log(`--- Setting up circuit: ${c.name} ---`);

    const circomFile = path.join(circuitsDir, `${c.name}.circom`);
    const r1csFile = path.join(circuitsDir, `${c.name}.r1cs`);
    const zkey0 = path.join(circuitsDir, `${c.name}_0000.zkey`);
    const zkeyFinal = path.join(circuitsDir, `${c.name}_final.zkey`);
    const vkeyJson = path.join(circuitsDir, `${c.name}_verification_key.json`);
    const solVerifier = path.join(contractsDir, `${c.contract}.sol`);

    // Compile circuit if needed
    if (!fs.existsSync(r1csFile)) {
      log(`Compiling ${c.name}.circom...`);
      run(`${circomBin} "${circomFile}" --r1cs --wasm --sym --output "${circuitsDir}"`);
    }

    // Run Groth16 Setup
    log(`Running groth16 setup for ${c.name}...`);
    run(`npx snarkjs groth16 setup "${r1csFile}" "${ptauPath}" "${zkey0}"`);

    // Contribute fresh CSPRNG entropy (repeat with independent parties for production)
    log(`Contributing to zkey for ${c.name}...`);
    const zkeyEntropy = process.env.CEREMONY_ENTROPY_3 || crypto.randomBytes(32).toString("hex");
    run(`npx snarkjs zkey contribute "${zkey0}" "${zkeyFinal}" --name="Contributor" -v -e="${zkeyEntropy}"`);
    run(`npx snarkjs zkey verify "${r1csFile}" "${ptauPath}" "${zkeyFinal}"`);
    
    // Export verification key
    log(`Exporting verification key for ${c.name}...`);
    run(`npx snarkjs zkey export verificationkey "${zkeyFinal}" "${vkeyJson}"`);

    // Export Solidity Verifier
    log(`Exporting Solidity Verifier for ${c.name}...`);
    run(`npx snarkjs zkey export solidityverifier "${zkeyFinal}" "${solVerifier}"`);

    // Rename the Solidity contract name from 'Verifier' to 'AgeRangeVerifier' / 'IncomeThresholdVerifier' / 'CredentialMembershipVerifier'
    log(`Renaming contract name in ${c.contract}.sol...`);
    let verifierCode = fs.readFileSync(solVerifier, "utf8");
    
    // Rename contract definition
    verifierCode = verifierCode.replace("contract Groth16Verifier", `contract ${c.contract}`);
    
    // Write back
    fs.writeFileSync(solVerifier, verifierCode, "utf8");

    // Cleanup intermediate zkey
    fs.unlinkSync(zkey0);
    log(`Finished setup for ${c.name}.`);
  }

  log("=== ALL TRUSTED SETUPS COMPLETE ===");
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
