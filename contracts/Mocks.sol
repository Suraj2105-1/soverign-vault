// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./interfaces/IVerifier.sol";

/**
 * @title MockVerifier
 * @notice Mock verifier for testing the ZKCredentialVerifier before/without compiling snarkjs artifacts
 */
contract MockVerifier is IVerifier {
    bool private _result = true;

    function setMockResult(bool result) external {
        _result = result;
    }

    function verifyProof(
        uint[2] calldata,
        uint[2][2] calldata,
        uint[2] calldata,
        uint[] calldata
    ) external view override returns (bool) {
        return _result;
    }
}
