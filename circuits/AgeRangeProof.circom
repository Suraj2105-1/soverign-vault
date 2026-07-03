pragma circom 2.1.0;

include "../node_modules/circomlib/circuits/comparators.circom";

/**
 * SovereignVault: Age Range Proof Circuit
 * Proves that age >= minAge AND age <= maxAge without revealing actual age
 * 
 * Inputs:
 *   - age (private): Actual age of the credential holder
 *   - minAge (public): Minimum age threshold (e.g., 18)
 *   - maxAge (public): Maximum age threshold (e.g., 150)
 * 
 * Output:
 *   - isValid (public): 1 if age is within [minAge, maxAge], 0 otherwise
 */
template AgeRangeProof(nBits) {
    signal input age;
    signal input minAge;
    signal input maxAge;
    signal output isValid;

    // Prove age >= minAge
    component lowerBound = GreaterEqThan(nBits);
    lowerBound.in[0] <== age;
    lowerBound.in[1] <== minAge;

    // Prove age <= maxAge
    component upperBound = LessEqThan(nBits);
    upperBound.in[0] <== age;
    upperBound.in[1] <== maxAge;

    // Both conditions must be true
    isValid <== lowerBound.out * upperBound.out;
}

// Instantiate with 32-bit integers
component main {public [minAge, maxAge]} = AgeRangeProof(32);
