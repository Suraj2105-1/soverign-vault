const { expect } = require("chai");
const { anyValue } = require("@nomicfoundation/hardhat-chai-matchers/withArgs");
const { ethers } = require("hardhat");

describe("SovereignVault Smart Contracts", function () {
  let owner, issuer, holder, user;
  let didRegistry, revocationRegistry, thresholdSigner;
  let zkVerifierImpl, zkVerifierProxy, zkVerifier;
  let mockVerifierAge, mockVerifierIncome, mockVerifierMembership, mockVerifierCredit;

  beforeEach(async function () {
    [owner, issuer, holder, user] = await ethers.getSigners();

    // 1. Deploy Registries and Signer
    const DIDRegistry = await ethers.getContractFactory("DIDRegistry");
    didRegistry = await DIDRegistry.deploy();
    await didRegistry.waitForDeployment();

    const RevocationRegistry = await ethers.getContractFactory("RevocationRegistry");
    revocationRegistry = await RevocationRegistry.deploy();
    await revocationRegistry.waitForDeployment();

    const ThresholdSigner = await ethers.getContractFactory("ThresholdSigner");
    thresholdSigner = await ThresholdSigner.deploy();
    await thresholdSigner.waitForDeployment();

    // 2. Deploy Mock ZK Verifiers
    const MockVerifier = await ethers.getContractFactory("MockVerifier");
    mockVerifierAge = await MockVerifier.deploy();
    await mockVerifierAge.waitForDeployment();
    
    mockVerifierIncome = await MockVerifier.deploy();
    await mockVerifierIncome.waitForDeployment();

    mockVerifierMembership = await MockVerifier.deploy();
    await mockVerifierMembership.waitForDeployment();

    mockVerifierCredit = await MockVerifier.deploy();
    await mockVerifierCredit.waitForDeployment();

    // 3. Deploy ZKCredentialVerifier implementation
    const ZKCredentialVerifier = await ethers.getContractFactory("ZKCredentialVerifier");
    zkVerifierImpl = await ZKCredentialVerifier.deploy();
    await zkVerifierImpl.waitForDeployment();

    // 4. Deploy Proxy pointing to Implementation
    const initData = zkVerifierImpl.interface.encodeFunctionData("initialize", [
      await didRegistry.getAddress(),
      await revocationRegistry.getAddress(),
      await thresholdSigner.getAddress()
    ]);

    const ZKCredentialVerifierProxy = await ethers.getContractFactory("ZKCredentialVerifierProxy");
    zkVerifierProxy = await ZKCredentialVerifierProxy.deploy(
      await zkVerifierImpl.getAddress(),
      initData
    );
    await zkVerifierProxy.waitForDeployment();

    // Attach verifier interface to proxy
    zkVerifier = ZKCredentialVerifier.attach(await zkVerifierProxy.getAddress());

    // Configure mock verifiers in ZKCredentialVerifier
    await zkVerifier.updateVerifiers(
      await mockVerifierAge.getAddress(),
      await mockVerifierIncome.getAddress(),
      await mockVerifierMembership.getAddress(),
      await mockVerifierCredit.getAddress()
    );
  });

  describe("DIDRegistry", function () {
    it("Should allow registering and retrieving a DID Document", async function () {
      const pubKey = ethers.toUtf8Bytes("holder-public-key");
      const ipfsPtr = "ipfs://QmHolderDID";

      await expect(didRegistry.connect(holder).createDID(holder.address, pubKey, ipfsPtr))
        .to.emit(didRegistry, "DIDCreated")
        .withArgs(holder.address, holder.address, ipfsPtr);

      expect(await didRegistry.isDIDActive(holder.address)).to.be.true;

      const [controller, publicKey, ipfsPointer] = await didRegistry.getDIDDocument(holder.address);
      expect(controller).to.equal(holder.address);
      expect(ethers.toUtf8String(publicKey)).to.equal("holder-public-key");
      expect(ipfsPointer).to.equal(ipfsPtr);
    });

    it("Should reject double registration", async function () {
      const pubKey = ethers.toUtf8Bytes("key");
      await didRegistry.connect(holder).createDID(holder.address, pubKey, "");
      await expect(
        didRegistry.connect(holder).createDID(holder.address, pubKey, "")
      ).to.be.revertedWith("DIDRegistry: DID already exists");
    });

    it("Should prevent squatting / registering someone else's DID", async function () {
      const pubKey = ethers.toUtf8Bytes("key");
      await expect(
        didRegistry.connect(user).createDID(holder.address, pubKey, "")
      ).to.be.revertedWith("DIDRegistry: DID must register itself");
    });

    it("Should keep a tombstone after revocation", async function () {
      const pubKey = ethers.toUtf8Bytes("key");
      await didRegistry.connect(holder).createDID(holder.address, pubKey, "");
      await didRegistry.connect(holder).revokeDID(holder.address);
      await expect(
        didRegistry.connect(holder).createDID(holder.address, pubKey, "")
      ).to.be.revertedWith("DIDRegistry: DID is revoked");
    });
  });

  describe("RevocationRegistry", function () {
    const listId = ethers.keccak256(ethers.toUtf8Bytes("revocation-list-1"));

    beforeEach(async function () {
      await revocationRegistry.connect(owner).createStatusList(listId, 1000, "Active list");
    });

    it("Should set and get revocation status correctly", async function () {
      expect(await revocationRegistry.getStatus(listId, 42)).to.be.false;

      await expect(revocationRegistry.connect(owner).setStatus(listId, 42, true))
        .to.emit(revocationRegistry, "StatusUpdated")
        .withArgs(listId, 42, true);

      expect(await revocationRegistry.getStatus(listId, 42)).to.be.true;
    });

    it("Should fail if out of bounds", async function () {
      await expect(
        revocationRegistry.connect(owner).setStatus(listId, 2000, true)
      ).to.be.revertedWith("RevocationRegistry: index out of bounds");
    });

    it("Should restrict updates to the list owner", async function () {
      await expect(
        revocationRegistry.connect(user).setStatus(listId, 42, true)
      ).to.be.revertedWith("RevocationRegistry: caller is not list owner");
    });

    it("Should only let the registry owner create status lists", async function () {
      const otherId = ethers.keccak256(ethers.toUtf8Bytes("attacker-list"));
      await expect(
        revocationRegistry.connect(user).createStatusList(otherId, 1000, "squat")
      ).to.be.reverted;
    });
  });

  describe("ThresholdSigner", function () {
    const groupId = ethers.keccak256(ethers.toUtf8Bytes("dkg-group-1"));

    it("Should register a DKG group address and verify signatures", async function () {
      // Simulate DKG public key coordinate hash
      const dkgWallet = ethers.Wallet.createRandom();
      await thresholdSigner.registerGroup(groupId, dkgWallet.address);

      expect(await thresholdSigner.isGroupActive(groupId)).to.be.true;

      // Sign mock message
      const msgHash = ethers.keccak256(ethers.toUtf8Bytes("credential-data"));
      const signature = await dkgWallet.signMessage(ethers.getBytes(msgHash));
      const sig = ethers.Signature.from(signature);

      const isValid = await thresholdSigner.verifyGroupSignature(
        groupId,
        ethers.hashMessage(ethers.getBytes(msgHash)),
        sig.v,
        sig.r,
        sig.s
      );
      expect(isValid).to.be.true;
    });
  });

  describe("ZKCredentialVerifier (UUPS Proxy & Verification)", function () {
    const credentialHash = ethers.keccak256(ethers.toUtf8Bytes("vc-hash"));
    const listId = ethers.keccak256(ethers.toUtf8Bytes("status-list-id"));
    const nonce = ethers.keccak256(ethers.toUtf8Bytes("nonce-1"));
    const a = [0, 0];
    const b = [[0, 0], [0, 0]];
    const c = [0, 0];
    const publicSignals = [1, 18, 150]; // [isValid, minAge, maxAge]

    beforeEach(async function () {
      // Create DID for holder
      await didRegistry.connect(holder).createDID(holder.address, ethers.toUtf8Bytes("key"), "");
      // Create revocation list
      await revocationRegistry.connect(owner).createStatusList(listId, 100, "Issuer revocation list");
    });

    it("Should verify a valid age range proof", async function () {
      await expect(
        zkVerifier.verifyCredentialProof(
          0, // Age proof type
          a, b, c,
          publicSignals,
          holder.address,
          credentialHash,
          nonce,
          listId,
          10
        )
      )
        .to.emit(zkVerifier, "CredentialVerified")
        .withArgs(holder.address, credentialHash, 0, anyValue);

      // Replay check
      await expect(
        zkVerifier.verifyCredentialProof(
          0,
          a, b, c,
          publicSignals,
          holder.address,
          credentialHash,
          nonce,
          listId,
          10
        )
      ).to.be.revertedWith("ZKCredentialVerifier: nonce already used");
    });

    it("Should reject verification if DID is inactive", async function () {
      const inactiveHolder = ethers.Wallet.createRandom().address;
      const testNonce = ethers.keccak256(ethers.toUtf8Bytes("nonce-inactive"));
      await expect(
        zkVerifier.verifyCredentialProof(
          0, a, b, c, publicSignals,
          inactiveHolder,
          credentialHash,
          testNonce,
          listId, 10
        )
      ).to.be.revertedWith("ZKCredentialVerifier: inactive holder DID");
    });

    it("Should reject verification if credential is revoked", async function () {
      await revocationRegistry.connect(owner).setStatus(listId, 10, true);
      const testNonce = ethers.keccak256(ethers.toUtf8Bytes("nonce-revoked"));

      await expect(
        zkVerifier.verifyCredentialProof(
          0, a, b, c, publicSignals,
          holder.address,
          credentialHash,
          testNonce,
          listId, 10
        )
      ).to.be.revertedWith("ZKCredentialVerifier: credential has been revoked");
    });

    it("Should reject verification if ZK proof fails validation", async function () {
      await mockVerifierAge.setMockResult(false);
      const testNonce = ethers.keccak256(ethers.toUtf8Bytes("nonce-zkfail"));

      await expect(
        zkVerifier.verifyCredentialProof(
          0, a, b, c, publicSignals,
          holder.address,
          credentialHash,
          testNonce,
          listId, 10
        )
      ).to.be.revertedWith("ZKCredentialVerifier: invalid ZK proof");
    });

    it("Should allow owner to upgrade implementation contract (UUPS)", async function () {
      const ZKCredentialVerifierV2 = await ethers.getContractFactory("ZKCredentialVerifier");
      const v2Impl = await ZKCredentialVerifierV2.deploy();
      await v2Impl.waitForDeployment();

      // Upgrade proxy to implementation V2
      await expect(zkVerifier.upgradeToAndCall(await v2Impl.getAddress(), "0x"))
        .to.emit(zkVerifier, "Upgraded");
    });
  });
});
