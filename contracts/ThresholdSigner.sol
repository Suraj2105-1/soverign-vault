// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";

/**
 * @title ThresholdSigner
 * @notice Manages DKG groups and verifies aggregated threshold signatures on-chain
 */
contract ThresholdSigner is Ownable {
    // Maps groupId to the recovered Ethereum address of the joint DKG public key
    mapping(bytes32 => address) private _groupPublicKeys;

    event GroupRegistered(bytes32 indexed groupId, address indexed jointAddress);
    event GroupRevoked(bytes32 indexed groupId);

    constructor() Ownable(msg.sender) {}

    /**
     * @notice Register the joint Ethereum address representing a DKG group's public key
     */
    function registerGroup(bytes32 groupId, address jointAddress) external onlyOwner {
        require(jointAddress != address(0), "ThresholdSigner: invalid joint address");
        _groupPublicKeys[groupId] = jointAddress;
        emit GroupRegistered(groupId, jointAddress);
    }

    /**
     * @notice Revoke a DKG group
     */
    function revokeGroup(bytes32 groupId) external onlyOwner {
        delete _groupPublicKeys[groupId];
        emit GroupRevoked(groupId);
    }

    /**
     * @notice Verify a threshold signature (r, s, v) on-chain
     * @param groupId ID of the signing DKG group
     * @param messageHash Hash of the credential data signed by the group
     * @param v ECDSA recovery byte (27 or 28)
     * @param r ECDSA r parameter
     * @param s ECDSA s parameter
     */
    function verifyGroupSignature(
        bytes32 groupId,
        bytes32 messageHash,
        uint8 v,
        bytes32 r,
        bytes32 s
    ) external view returns (bool) {
        address expectedAddress = _groupPublicKeys[groupId];
        require(expectedAddress != address(0), "ThresholdSigner: group not registered");

        (address recovered, ECDSA.RecoverError err, ) = ECDSA.tryRecover(messageHash, v, r, s);
        return err == ECDSA.RecoverError.NoError && recovered != address(0) && recovered == expectedAddress;
    }

    /**
     * @notice Helper to check if a group is active
     */
    function isGroupActive(bytes32 groupId) external view returns (bool) {
        return _groupPublicKeys[groupId] != address(0);
    }

    /**
     * @notice Get the Ethereum address representing the group public key
     */
    function getGroupAddress(bytes32 groupId) external view returns (address) {
        return _groupPublicKeys[groupId];
    }
}
