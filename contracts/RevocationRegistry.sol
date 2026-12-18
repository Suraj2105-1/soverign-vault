// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * @title RevocationRegistry
 * @notice W3C StatusList2021-compliant space-efficient revocation registry using bitmaps.
 */
contract RevocationRegistry is Ownable {
    constructor() Ownable(msg.sender) {}

    struct StatusList {
        address owner;
        uint256[] bitmap;
        uint256 length;
        string description;
    }

    // Mapping from listId to StatusList structure
    mapping(bytes32 => StatusList) private _statusLists;

    event StatusListCreated(bytes32 indexed listId, address indexed owner, uint256 length);
    event StatusUpdated(bytes32 indexed listId, uint256 indexed index, bool status);

    modifier onlyListOwner(bytes32 listId) {
        require(_statusLists[listId].owner == msg.sender, "RevocationRegistry: caller is not list owner");
        _;
    }

    /**
     * @notice Create a new status list (bitmap)
     * @param listId Unique identifier for the status list
     * @param capacity The number of bits/credentials supported in this list
     * @param description Brief description or name of the list
     */
    function createStatusList(
        bytes32 listId,
        uint256 capacity,
        string calldata description
    ) external onlyOwner {
        require(_statusLists[listId].owner == address(0), "RevocationRegistry: listId already exists");
        require(capacity > 0, "RevocationRegistry: capacity must be greater than zero");
        require(capacity <= 1_000_000, "RevocationRegistry: capacity too large");

        // Calculate array size: capacity / 256 (rounded up)
        uint256 arraySize = (capacity + 255) / 256;
        uint256[] memory bitmap = new uint256[](arraySize);

        _statusLists[listId] = StatusList({
            owner: msg.sender,
            bitmap: bitmap,
            length: capacity,
            description: description
        });

        emit StatusListCreated(listId, msg.sender, capacity);
    }

    /**
     * @notice Set status of a specific credential index in a list
     * @param listId The list ID
     * @param index The bit index of the credential
     * @param status True if revoked/suspended, False if active
     */
    function setStatus(
        bytes32 listId,
        uint256 index,
        bool status
    ) external onlyListOwner(listId) {
        StatusList storage list = _statusLists[listId];
        require(index < list.length, "RevocationRegistry: index out of bounds");

        uint256 arrayIndex = index / 256;
        uint256 bitPosition = index % 256;

        if (status) {
            list.bitmap[arrayIndex] |= (1 << bitPosition);
        } else {
            list.bitmap[arrayIndex] &= ~(1 << bitPosition);
        }

        emit StatusUpdated(listId, index, status);
    }

    /**
     * @notice Check the status of a specific credential index in a list
     * @return True if revoked/suspended, False if active
     */
    function getStatus(bytes32 listId, uint256 index) external view returns (bool) {
        StatusList memory list = _statusLists[listId];
        require(list.owner != address(0), "RevocationRegistry: status list does not exist");
        require(index < list.length, "RevocationRegistry: index out of bounds");

        uint256 arrayIndex = index / 256;
        uint256 bitPosition = index % 256;

        uint256 bitValue = (list.bitmap[arrayIndex] >> bitPosition) & 1;
        return bitValue == 1;
    }

    /**
     * @notice Get list details
     */
    function getStatusListDetails(bytes32 listId) external view returns (
        address owner,
        uint256 length,
        string memory description
    ) {
        StatusList memory list = _statusLists[listId];
        require(list.owner != address(0), "RevocationRegistry: status list does not exist");
        return (list.owner, list.length, list.description);
    }
}
