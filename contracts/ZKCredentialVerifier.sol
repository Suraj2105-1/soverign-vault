// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts-upgradeable/proxy/utils/Initializable.sol";
import "@openzeppelin/contracts-upgradeable/proxy/utils/UUPSUpgradeable.sol";
import "@openzeppelin/contracts-upgradeable/access/OwnableUpgradeable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "./interfaces/IVerifier.sol";

interface IDIDRegistry {
    function isDIDActive(address did) external view returns (bool);
}

interface IRevocationRegistry {
    function getStatus(bytes32 listId, uint256 index) external view returns (bool);
}

/**
 * @title ZKCredentialVerifier
 * @notice Verifies privacy-preserving ZK credentials on-chain.
 * @dev UUPS Upgradeable implementation, integrating DIDRegistry, RevocationRegistry, and Snarkjs verifiers.
 */
contract ZKCredentialVerifier is 
    Initializable, 
    UUPSUpgradeable, 
    OwnableUpgradeable,
    ReentrancyGuard
{
    // ============ State Variables ============

    address public didRegistry;
    address public revocationRegistry;
    address public thresholdSigner;

    address public verifierAge;
    address public verifierIncome;
    address public verifierMembership;
    address public verifierCredit;

    // Anti-replay protection
    mapping(bytes32 => bool) private _usedNonces;

    // Reserved storage gap for future upgrades
    uint256[50] private __gap;

    // ============ Events ============

    event CredentialVerified(
        address indexed holderDID,
        bytes32 indexed credentialHash,
        uint8 proofType,
        uint256 timestamp
    );

    event VerifiersUpdated(address verifierAge, address verifierIncome, address verifierMembership, address verifierCredit);

    /// @custom:oz-upgrades-unsafe-allow constructor
    constructor() {
        _disableInitializers();
    }

    /**
     * @notice UUPS initializer
     */
    function initialize(
        address didRegistryAddress,
        address revocationRegistryAddress,
        address thresholdSignerAddress
    ) external initializer {
        __Ownable_init(msg.sender);

        require(didRegistryAddress != address(0), "ZKCredentialVerifier: invalid DID registry");
        require(revocationRegistryAddress != address(0), "ZKCredentialVerifier: invalid Revocation registry");
        require(thresholdSignerAddress != address(0), "ZKCredentialVerifier: invalid Threshold signer");

        didRegistry = didRegistryAddress;
        revocationRegistry = revocationRegistryAddress;
        thresholdSigner = thresholdSignerAddress;
    }

    /**
     * @notice Update the Snarkjs verifier contract addresses
     */
    function updateVerifiers(
        address ageVerifier,
        address incomeVerifier,
        address membershipVerifier,
        address creditVerifier
    ) external onlyOwner {
        require(
            ageVerifier != address(0) && incomeVerifier != address(0) &&
            membershipVerifier != address(0) && creditVerifier != address(0),
            "ZKCredentialVerifier: zero verifier address"
        );
        verifierAge = ageVerifier;
        verifierIncome = incomeVerifier;
        verifierMembership = membershipVerifier;
        verifierCredit = creditVerifier;
        emit VerifiersUpdated(ageVerifier, incomeVerifier, membershipVerifier, creditVerifier);
    }

    /**
     * @notice Verifies a ZK-SNARK credential proof on-chain
     * @param proofType 0 = AgeRange, 1 = IncomeThreshold, 2 = CredentialMembership
     * @param a Groth16 proof element A
     * @param b Groth16 proof element B
     * @param c Groth16 proof element C
     * @param publicSignals Public outputs (the first element [0] must be 1 indicating validity)
     * @param holderDID DID address of the credential holder
     * @param credentialHash Unique hash of the verifiable credential
     * @param nonce Replay prevention nonce
     * @param revocationListId ID of the status list in RevocationRegistry
     * @param revocationIndex Index of the credential status bit
     */
    function verifyCredentialProof(
        uint8 proofType,
        uint[2] calldata a,
        uint[2][2] calldata b,
        uint[2] calldata c,
        uint[] calldata publicSignals,
        address holderDID,
        bytes32 credentialHash,
        bytes32 nonce,
        bytes32 revocationListId,
        uint256 revocationIndex
    ) external nonReentrant returns (bool) {
        // 1. Anti-replay check
        require(!_usedNonces[nonce], "ZKCredentialVerifier: nonce already used");
        _usedNonces[nonce] = true;

        // 2. DID status check
        require(IDIDRegistry(didRegistry).isDIDActive(holderDID), "ZKCredentialVerifier: inactive holder DID");

        // 3. Revocation check
        bool isRevoked = IRevocationRegistry(revocationRegistry).getStatus(revocationListId, revocationIndex);
        require(!isRevoked, "ZKCredentialVerifier: credential has been revoked");

        // 4. Verify ZK Proof via Snarkjs
        address targetVerifier;
        bytes memory callData;
        if (proofType == 0) {
            targetVerifier = verifierAge;
            require(publicSignals.length == 3, "ZKCredentialVerifier: invalid public signals length for AgeRange");
            uint256[3] memory inputs = [publicSignals[0], publicSignals[1], publicSignals[2]];
            callData = abi.encodeWithSignature(
                "verifyProof(uint256[2],uint256[2][2],uint256[2],uint256[3])",
                a, b, c, inputs
            );
        } else if (proofType == 1) {
            targetVerifier = verifierIncome;
            require(publicSignals.length == 2, "ZKCredentialVerifier: invalid public signals length for IncomeThreshold");
            uint256[2] memory inputs = [publicSignals[0], publicSignals[1]];
            callData = abi.encodeWithSignature(
                "verifyProof(uint256[2],uint256[2][2],uint256[2],uint256[2])",
                a, b, c, inputs
            );
        } else if (proofType == 2) {
            targetVerifier = verifierMembership;
            require(publicSignals.length == 2, "ZKCredentialVerifier: invalid public signals length for Membership");
            uint256[2] memory inputs = [publicSignals[0], publicSignals[1]];
            callData = abi.encodeWithSignature(
                "verifyProof(uint256[2],uint256[2][2],uint256[2],uint256[2])",
                a, b, c, inputs
            );
        } else if (proofType == 3) {
            targetVerifier = verifierCredit;
            require(publicSignals.length == 2, "ZKCredentialVerifier: invalid public signals length for CreditScore");
            uint256[2] memory inputs = [publicSignals[0], publicSignals[1]];
            callData = abi.encodeWithSignature(
                "verifyProof(uint256[2],uint256[2][2],uint256[2],uint256[2])",
                a, b, c, inputs
            );
        } else {
            revert("ZKCredentialVerifier: invalid proof type");
        }
        
        require(targetVerifier != address(0), "ZKCredentialVerifier: verifier not configured");

        (bool success, bytes memory returnData) = targetVerifier.staticcall(callData);
        require(success, "ZKCredentialVerifier: ZK verifier call reverted");
        bool proofValid = abi.decode(returnData, (bool));
        require(proofValid, "ZKCredentialVerifier: invalid ZK proof");

        // 5. Verify that proof asserts validity (first public signal must be 1)
        require(publicSignals[0] == 1, "ZKCredentialVerifier: proof does not assert validity");

        emit CredentialVerified(holderDID, credentialHash, proofType, block.timestamp);
        return true;
    }

    /**
     * @notice Check if a nonce has been used
     */
    function isNonceUsed(bytes32 nonce) external view returns (bool) {
        return _usedNonces[nonce];
    }

    /**
     * @dev Restricts upgrades to owner
     */
    function _authorizeUpgrade(address newImplementation) internal override onlyOwner {}
}
