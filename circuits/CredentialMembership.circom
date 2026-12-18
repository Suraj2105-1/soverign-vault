pragma circom 2.1.0;

include "../node_modules/circomlib/circuits/poseidon.circom";
include "../node_modules/circomlib/circuits/comparators.circom";

/**
 * SovereignVault: Credential Membership Proof Circuit
 * Proves that a credential hash (leaf) is included in the Merkle root of valid credentials
 *
 * Inputs:
 *   - leaf (private): Hash of the credential
 *   - root (public): Merkle root of the registry
 *   - pathElements (private): Siblings on the path to the root
 *   - pathIndices (private): 0/1 bits indicating left/right path selection
 *
 * Output:
 *   - isValid (public): 1 if the calculated root matches the public root, 0 otherwise
 */
template CredentialMembership(levels) {
    signal input leaf;
    signal input root;
    signal input pathElements[levels];
    signal input pathIndices[levels];
    signal output isValid;

    signal hashes[levels + 1];
    hashes[0] <== leaf;

    component poseidon[levels];
    
    // In Circom, signals cannot be declared inside loop bodies.
    // They must be declared at the template level.
    signal left[levels];
    signal right[levels];
    
    for (var i = 0; i < levels; i++) {
        // pathIndices must be strictly boolean (0 or 1)
        pathIndices[i] * (pathIndices[i] - 1) === 0;
        poseidon[i] = Poseidon(2);

        // Selection logic:
        // If pathIndices[i] == 0: left = hashes[i], right = pathElements[i]
        // If pathIndices[i] == 1: left = pathElements[i], right = hashes[i]
        left[i] <== pathIndices[i] * (pathElements[i] - hashes[i]) + hashes[i];
        right[i] <== pathIndices[i] * (hashes[i] - pathElements[i]) + pathElements[i];

        poseidon[i].inputs[0] <== left[i];
        poseidon[i].inputs[1] <== right[i];

        hashes[i + 1] <== poseidon[i].out;
    }

    // Check if hashes[levels] == root
    component eq = IsEqual();
    eq.in[0] <== hashes[levels];
    eq.in[1] <== root;
    
    isValid <== eq.out;
}

component main {public [root]} = CredentialMembership(8);
