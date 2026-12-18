const fs = require('fs');
const path = require('path');
const { ethers } = require('ethers');

const ARTIFACTS_DIR = path.resolve(__dirname, '../artifacts/contracts');
const DEPLOYED_ADDRESSES_PATH = path.resolve(__dirname, '../deployed_addresses.json');

function getArtifact(contractName) {
    let folder = contractName;
    // Special folders for verifiers
    if (contractName === 'AgeRangeVerifier') folder = 'AgeRangeVerifier.sol';
    else if (contractName === 'IncomeThresholdVerifier') folder = 'IncomeThresholdVerifier.sol';
    else if (contractName === 'CredentialMembershipVerifier') folder = 'CredentialMembershipVerifier.sol';
    else if (contractName === 'CreditScoreVerifier') folder = 'CreditScoreVerifier.sol';
    else if (contractName === 'ZKCredentialVerifierProxy') folder = 'ZKCredentialVerifierProxy.sol';
    else folder = contractName + '.sol';

    const filePath = path.join(ARTIFACTS_DIR, folder, contractName + '.json');
    if (!fs.existsSync(filePath)) {
        throw new Error(`Artifact for ${contractName} not found at ${filePath}`);
    }
    const data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    return { abi: data.abi, bytecode: data.bytecode };
}

async function getWallet() {
    const rpcUrl = process.env.RPC_URL || "http://127.0.0.1:8545";
    const privateKey = process.env.SIGNER_KEY;
    if (!privateKey) {
        throw new Error("SIGNER_KEY environment variable is required");
    }
    const provider = new ethers.JsonRpcProvider(rpcUrl);
    return new ethers.Wallet(privateKey, provider);
}

async function deploy() {
    const wallet = await getWallet();

    const didRegistryArt = getArtifact('DIDRegistry');
    const revocationRegistryArt = getArtifact('RevocationRegistry');
    const thresholdSignerArt = getArtifact('ThresholdSigner');
    const ageVerifierArt = getArtifact('AgeRangeVerifier');
    const incomeVerifierArt = getArtifact('IncomeThresholdVerifier');
    const membershipVerifierArt = getArtifact('CredentialMembershipVerifier');
    const creditVerifierArt = getArtifact('CreditScoreVerifier');
    const zkVerifierImplArt = getArtifact('ZKCredentialVerifier');
    const zkProxyArt = getArtifact('ZKCredentialVerifierProxy');

    let nonce = await wallet.provider.getTransactionCount(wallet.address, 'pending');

    // Deploy registries & threshold signer
    const didFactory = new ethers.ContractFactory(didRegistryArt.abi, didRegistryArt.bytecode, wallet);
    const didContract = await didFactory.deploy({ nonce: nonce++ });
    await didContract.waitForDeployment();
    const didAddr = await didContract.getAddress();

    const revocationFactory = new ethers.ContractFactory(revocationRegistryArt.abi, revocationRegistryArt.bytecode, wallet);
    const revocationContract = await revocationFactory.deploy({ nonce: nonce++ });
    await revocationContract.waitForDeployment();
    const revocationAddr = await revocationContract.getAddress();

    const thresholdFactory = new ethers.ContractFactory(thresholdSignerArt.abi, thresholdSignerArt.bytecode, wallet);
    const thresholdContract = await thresholdFactory.deploy({ nonce: nonce++ });
    await thresholdContract.waitForDeployment();
    const thresholdAddr = await thresholdContract.getAddress();

    // Deploy ZK verifiers
    const ageVerifierFactory = new ethers.ContractFactory(ageVerifierArt.abi, ageVerifierArt.bytecode, wallet);
    const ageVerifierContract = await ageVerifierFactory.deploy({ nonce: nonce++ });
    await ageVerifierContract.waitForDeployment();
    const ageVerifierAddr = await ageVerifierContract.getAddress();

    const incomeVerifierFactory = new ethers.ContractFactory(incomeVerifierArt.abi, incomeVerifierArt.bytecode, wallet);
    const incomeVerifierContract = await incomeVerifierFactory.deploy({ nonce: nonce++ });
    await incomeVerifierContract.waitForDeployment();
    const incomeVerifierAddr = await incomeVerifierContract.getAddress();

    const membershipVerifierFactory = new ethers.ContractFactory(membershipVerifierArt.abi, membershipVerifierArt.bytecode, wallet);
    const membershipVerifierContract = await membershipVerifierFactory.deploy({ nonce: nonce++ });
    await membershipVerifierContract.waitForDeployment();
    const membershipVerifierAddr = await membershipVerifierContract.getAddress();

    const creditVerifierFactory = new ethers.ContractFactory(creditVerifierArt.abi, creditVerifierArt.bytecode, wallet);
    const creditVerifierContract = await creditVerifierFactory.deploy({ nonce: nonce++ });
    await creditVerifierContract.waitForDeployment();
    const creditVerifierAddr = await creditVerifierContract.getAddress();

    // Deploy ZKCredentialVerifier implementation
    const zkImplFactory = new ethers.ContractFactory(zkVerifierImplArt.abi, zkVerifierImplArt.bytecode, wallet);
    const zkImplContract = await zkImplFactory.deploy({ nonce: nonce++ });
    await zkImplContract.waitForDeployment();
    const zkImplAddr = await zkImplContract.getAddress();

    // Deploy proxy
    const iface = new ethers.Interface(zkVerifierImplArt.abi);
    const initData = iface.encodeFunctionData("initialize", [didAddr, revocationAddr, thresholdAddr]);
    const proxyFactory = new ethers.ContractFactory(zkProxyArt.abi, zkProxyArt.bytecode, wallet);
    const proxyContract = await proxyFactory.deploy(zkImplAddr, initData, { nonce: nonce++ });
    await proxyContract.waitForDeployment();
    const proxyAddr = await proxyContract.getAddress();

    // Attach ZKCredentialVerifier to proxy and update verifiers
    const zkVerifier = new ethers.Contract(proxyAddr, zkVerifierImplArt.abi, wallet);
    const tx = await zkVerifier.updateVerifiers(ageVerifierAddr, incomeVerifierAddr, membershipVerifierAddr, creditVerifierAddr, { nonce: nonce++ });
    await tx.wait();

    const addresses = {
        didRegistry: didAddr,
        revocationRegistry: revocationAddr,
        thresholdSigner: thresholdAddr,
        ageVerifier: ageVerifierAddr,
        incomeVerifier: incomeVerifierAddr,
        membershipVerifier: membershipVerifierAddr,
        creditVerifier: creditVerifierAddr,
        zkCredentialVerifierImpl: zkImplAddr,
        zkCredentialVerifierProxy: proxyAddr
    };

    fs.writeFileSync(DEPLOYED_ADDRESSES_PATH, JSON.stringify(addresses, null, 2));
    console.log(JSON.stringify({ status: "success", addresses }));
}

async function registerGroup(groupId, groupAddress) {
    const wallet = await getWallet();
    const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
    const thresholdSignerArt = getArtifact('ThresholdSigner');
    const thresholdSigner = new ethers.Contract(addresses.thresholdSigner, thresholdSignerArt.abi, wallet);
    
    const isActive = await thresholdSigner.isGroupActive(groupId);
    if (isActive) {
        console.log(JSON.stringify({ status: "success", txHash: "already_registered" }));
        return;
    }

    const tx = await thresholdSigner.registerGroup(groupId, groupAddress);
    const receipt = await tx.wait();
    console.log(JSON.stringify({ status: "success", txHash: receipt.hash }));
}

async function health() {
    const wallet = await getWallet();
    const chainId = (await wallet.provider.getNetwork()).chainId;
    let proxyCode = "0x";
    if (fs.existsSync(DEPLOYED_ADDRESSES_PATH)) {
        const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
        if (addresses.zkCredentialVerifierProxy) {
            proxyCode = await wallet.provider.getCode(addresses.zkCredentialVerifierProxy);
        }
    }
    console.log(JSON.stringify({ status: "success", chainId: Number(chainId), hasDeployment: proxyCode !== "0x" }));
}

async function registerDid(didAddress, pubKeyHex, ipfsPointer) {
    const wallet = await getWallet();
    if (didAddress.toLowerCase() !== wallet.address.toLowerCase()) {
        throw new Error("DID must be registered by its own address (did == signer)");
    }
    const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
    const didRegistryArt = getArtifact('DIDRegistry');
    const didRegistry = new ethers.Contract(addresses.didRegistry, didRegistryArt.abi, wallet);

    const isActive = await didRegistry.isDIDActive(didAddress);
    const hex = pubKeyHex.startsWith("0x") ? pubKeyHex : "0x" + pubKeyHex;
    const pubKeyBytes = ethers.getBytes(hex);
    let tx;
    if (isActive) {
        tx = await didRegistry.updateDID(didAddress, pubKeyBytes, ipfsPointer);
    } else {
        tx = await didRegistry.createDID(didAddress, pubKeyBytes, ipfsPointer);
    }
    const receipt = await tx.wait();
    console.log(JSON.stringify({ status: "success", txHash: receipt.hash }));
}

async function initRevocation(listId) {
    const wallet = await getWallet();
    const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
    const revocationRegistryArt = getArtifact('RevocationRegistry');
    const revocationRegistry = new ethers.Contract(addresses.revocationRegistry, revocationRegistryArt.abi, wallet);
    let exists = true;
    try {
        await revocationRegistry.getStatusListDetails(listId);
    } catch (e) {
        exists = false;
    }
    if (!exists) {
        const tx = await revocationRegistry.createStatusList(listId, 1000, "SovereignVault Revocation List");
        await tx.wait();
    }
    console.log(JSON.stringify({ status: "success" }));
}

async function setRevocation(listId, index, status) {
    const wallet = await getWallet();
    const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
    const revocationRegistryArt = getArtifact('RevocationRegistry');
    const revocationRegistry = new ethers.Contract(addresses.revocationRegistry, revocationRegistryArt.abi, wallet);

    let exists = true;
    try {
        await revocationRegistry.getStatusListDetails(listId);
    } catch (e) {
        exists = false;
    }

    if (!exists) {
        const tx1 = await revocationRegistry.createStatusList(listId, 1000, "SovereignVault Revocation List");
        await tx1.wait();
    }

    const tx = await revocationRegistry.setStatus(listId, index, status);
    const receipt = await tx.wait();
    console.log(JSON.stringify({ status: "success", txHash: receipt.hash }));
}

async function verifyProof(proofType, aJson, bJson, cJson, publicSignalsJson, holderDID, credentialHash, nonce, revocationListId, revocationIndex) {
    const wallet = await getWallet();
    const addresses = JSON.parse(fs.readFileSync(DEPLOYED_ADDRESSES_PATH, 'utf8'));
    const zkVerifierImplArt = getArtifact('ZKCredentialVerifier');
    const zkVerifier = new ethers.Contract(addresses.zkCredentialVerifierProxy, zkVerifierImplArt.abi, wallet);

    const a = JSON.parse(aJson);
    const b = JSON.parse(bJson);
    const c = JSON.parse(cJson);
    const publicSignals = JSON.parse(publicSignalsJson);
    
    // Strip did:ethr: prefix if present, otherwise ethers.js tries to resolve it as an ENS name
    const formattedDID = holderDID.startsWith('did:ethr:') ? holderDID.substring(9) : holderDID;

    try {
        const tx = await zkVerifier.verifyCredentialProof(
            parseInt(proofType, 10),
            a, b, c,
            publicSignals,
            formattedDID,
            credentialHash,
            nonce,
            revocationListId,
            BigInt(revocationIndex)
        );
        const receipt = await tx.wait();
        console.log(JSON.stringify({
            status: "success",
            txHash: receipt.hash,
            gasUsed: receipt.gasUsed.toString(),
            blockNumber: receipt.blockNumber
        }));
    } catch (e) {
        console.log(JSON.stringify({
            status: "failed",
            error: e.message
        }));
    }
}

async function main() {
    const args = process.argv.slice(2);
    const cmd = args[0];

    try {
        if (cmd === 'deploy') {
            await deploy();
        } else if (cmd === 'health') {
            await health();
        } else if (cmd === 'register-group') {
            await registerGroup(args[1], args[2]);
        } else if (cmd === 'register-did') {
            await registerDid(args[1], args[2], args[3]);
        } else if (cmd === 'init-revocation') {
            await initRevocation(args[1]);
        } else if (cmd === 'set-revocation') {
            await setRevocation(args[1], parseInt(args[2], 10), args[3] === 'true');
        } else if (cmd === 'verify-proof') {
            await verifyProof(args[1], args[2], args[3], args[4], args[5], args[6], args[7], args[8], args[9], args[10]);
        } else {
            console.error(JSON.stringify({ status: "error", message: `Unknown command: ${cmd}` }));
            process.exit(1);
        }
    } catch (error) {
        console.error(JSON.stringify({ status: "error", message: error.message, stack: error.stack }));
        process.exit(1);
    }
}

main();
