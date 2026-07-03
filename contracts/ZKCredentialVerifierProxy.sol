// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol";

/**
 * @title ZKCredentialVerifierProxy
 * @notice ERC1967 proxy for UUPS upgradeable ZKCredentialVerifier contract
 */
contract ZKCredentialVerifierProxy is ERC1967Proxy {
    /**
     * @notice Construct the proxy
     * @param _logic Address of the initial ZKCredentialVerifier implementation contract
     * @param _data Initializer function call bytes (ZKCredentialVerifier.initialize)
     */
    constructor(
        address _logic,
        bytes memory _data
    ) ERC1967Proxy(_logic, _data) {}
}
