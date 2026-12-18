// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title DIDRegistry
 * @notice W3C compliant Decentralized Identifier (DID) Registry
 * @dev Maps identifiers to controller addresses and IPFS document pointers.
 */
contract DIDRegistry {
    struct DIDDocument {
        address controller;
        bytes publicKey;
        string ipfsPointer;
        uint256 updated;
    }

    // Mapping from DID address to DID Document
    mapping(address => DIDDocument) private _registry;
    // Tombstones prevent re-registration of revoked DIDs
    mapping(address => bool) private _revoked;

    event DIDCreated(address indexed did, address indexed controller, string ipfsPointer);
    event DIDUpdated(address indexed did, address indexed controller, string ipfsPointer);
    event DIDRevoked(address indexed did);

    modifier onlyController(address did) {
        require(_registry[did].controller == msg.sender, "DIDRegistry: caller is not the controller");
        _;
    }

    /**
     * @notice Register a new DID
     * @param did The address representing the identity (usually issuer or user public key hash)
     * @param publicKey Verification key bytes
     * @param ipfsPointer Pointer to W3C JSON-LD metadata document
     */
    function createDID(
        address did,
        bytes calldata publicKey,
        string calldata ipfsPointer
    ) external {
        require(did != address(0), "DIDRegistry: zero address");
        require(did == msg.sender, "DIDRegistry: DID must register itself");
        require(!_revoked[did], "DIDRegistry: DID is revoked");
        require(_registry[did].controller == address(0), "DIDRegistry: DID already exists");
        require(publicKey.length > 0, "DIDRegistry: empty public key");
        
        _registry[did] = DIDDocument({
            controller: msg.sender,
            publicKey: publicKey,
            ipfsPointer: ipfsPointer,
            updated: block.timestamp
        });

        emit DIDCreated(did, msg.sender, ipfsPointer);
    }

    /**
     * @notice Update an existing DID Document
     */
    function updateDID(
        address did,
        bytes calldata publicKey,
        string calldata ipfsPointer
    ) external onlyController(did) {
        _registry[did].publicKey = publicKey;
        _registry[did].ipfsPointer = ipfsPointer;
        _registry[did].updated = block.timestamp;

        emit DIDUpdated(did, msg.sender, ipfsPointer);
    }

    /**
     * @notice Revoke/delete a DID Document
     */
    function revokeDID(address did) external onlyController(did) {
        delete _registry[did];
        _revoked[did] = true;
        emit DIDRevoked(did);
    }

    /**
     * @notice Retrieve DID Document information
     */
    function getDIDDocument(address did) external view returns (
        address controller,
        bytes memory publicKey,
        string memory ipfsPointer,
        uint256 updated
    ) {
        DIDDocument memory doc = _registry[did];
        require(doc.controller != address(0), "DIDRegistry: DID does not exist");
        return (doc.controller, doc.publicKey, doc.ipfsPointer, doc.updated);
    }

    /**
     * @notice Check if a DID exists
     */
    function isDIDActive(address did) external view returns (bool) {
        return _registry[did].controller != address(0);
    }
}
