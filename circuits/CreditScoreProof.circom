pragma circom 2.1.0;

include "../node_modules/circomlib/circuits/comparators.circom";

/**
 * SovereignVault: Credit Score Proof Circuit
 * Proves that creditScore >= threshold without revealing actual credit score
 * 
 * Inputs:
 *   - creditScore (private): Actual credit score of the credential holder
 *   - threshold (public): Minimum credit score threshold
 * 
 * Output:
 *   - isValid (public): 1 if creditScore >= threshold, 0 otherwise
 */
template CreditScoreProof(nBits) {
    signal input creditScore;
    signal input threshold;
    signal output isValid;

    // Prove creditScore >= threshold
    component comp = GreaterEqThan(nBits);
    comp.in[0] <== creditScore;
    comp.in[1] <== threshold;

    isValid <== comp.out;
}

// Instantiate with 32-bit integers
component main {public [threshold]} = CreditScoreProof(32);
