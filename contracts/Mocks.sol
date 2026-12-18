// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title MockVerifier
 * @notice Test-only mock verifier. Implements the exact selectors the
 *         ZKCredentialVerifier calls (2- and 3-public-signal variants).
 */
contract MockVerifier {
    bool private _result = true;

    function setMockResult(bool result) external {
        _result = result;
    }

    function verifyProof(
        uint256[2] calldata,
        uint256[2][2] calldata,
        uint256[2] calldata,
        uint256[3] calldata
    ) external view returns (bool) {
        return _result;
    }

    function verifyProof(
        uint256[2] calldata,
        uint256[2][2] calldata,
        uint256[2] calldata,
        uint256[2] calldata
    ) external view returns (bool) {
        return _result;
    }
}
