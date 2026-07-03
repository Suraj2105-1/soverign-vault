pragma circom 2.1.0;

include "../node_modules/circomlib/circuits/comparators.circom";

/**
 * SovereignVault: Income Threshold Proof Circuit
 * Proves that income >= threshold without revealing actual income
 * 
 * Inputs:
 *   - income (private): Actual income of the credential holder
 *   - threshold (public): Minimum income threshold
 * 
 * Output:
 *   - isValid (public): 1 if income >= threshold, 0 otherwise
 */
template IncomeThresholdProof(nBits) {
    signal input income;
    signal input threshold;
    signal output isValid;

    // Prove income >= threshold
    component comp = GreaterEqThan(nBits);
    comp.in[0] <== income;
    comp.in[1] <== threshold;

    isValid <== comp.out;
}

// Instantiate with 32-bit integers
component main {public [threshold]} = IncomeThresholdProof(32);
