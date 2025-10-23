import random
import math
import numpy as np


def binary_entropy(eps: float) -> float:
    """
    Compute the binary entropy H_b(eps).

    Parameters
    ----------
    eps : float
        The estimated bit error rate (0 <= eps <= 1).

    Returns
    -------
    float
        The binary entropy value:
            H_b(eps) = -eps*log2(eps) - (1-eps)*log2(1-eps)
        which quantifies the uncertainty (information content)
        of a Bernoulli random variable with probability eps.
    """
    if eps == 0 or eps == 1:
        # Edge cases: entropy is zero when the variable is deterministic.
        return 0.0
    return -eps * math.log2(eps) - (1 - eps) * math.log2(1 - eps)


def privacy_amplification(bits_in, eps=0.05, f=1.1):
    """
    Perform Privacy Amplification using a universal-hash approach.

    This function compresses the reconciled key shared by Alice and Bob
    to eliminate any residual information that an eavesdropper (Eve)
    may have obtained during transmission or error correction.

    Parameters
    ----------
    bits_in : list[int]
        Input bit string (length N) representing the reconciled key.
    eps : float
        Estimated quantum bit error rate (QBER) after reconciliation.
    f : float
        Reconciliation efficiency factor (accounts for non-ideal correction).

    Returns
    -------
    bits_out : list[int]
        The final secret key of length L after privacy amplification.
    L : int
        The resulting key length.
    G : np.ndarray
        The generator matrix used for the linear compression.
    """
    N = len(bits_in)

    # ---------------------------------------------------------------
    # Step 1. Estimate Eve’s information s(eps)
    # ---------------------------------------------------------------
    # Eve's potential knowledge per bit is modeled as:
    # s(ε) = H_b(ε) + f(ε) * H_b(ε)
    # where f(ε) ≥ 1 reflects the inefficiency of the error-correction step.
    s_eps = binary_entropy(eps) + f * binary_entropy(eps)

    # ---------------------------------------------------------------
    # Step 2. Compute the final output key length
    # ---------------------------------------------------------------
    # Only a fraction (1 - s_eps) of bits remain secure after removing
    # Eve’s potential knowledge.
    L = int(N * (1 - s_eps))
    if L <= 0:
        # If the estimated Eve information exceeds the total entropy,
        # the secret key length becomes zero — the protocol must abort.
        raise ValueError("Key length reduced to zero by Privacy Amplification")

    # ---------------------------------------------------------------
    # Step 3. Construct the generator matrix G = [I_L | T]
    # ---------------------------------------------------------------
    # I_L : LxL identity matrix ensures the output key bits are linearly
    #       independent.
    # T   : Lx(N-L) random binary matrix provides the hashing randomness
    #       required for universal hashing security.
    T = np.random.randint(0, 2, size=(L, N - L), dtype=int)
    I = np.identity(L, dtype=int)
    G = np.concatenate((I, T), axis=1)  # Resulting matrix shape: L x N

    print(f"Generator matrix G shape: {G.shape}")
    print(f"Estimated Eve information s(eps) = {s_eps:.4f}")
    print(f"Reconciliation efficiency factor f = {f}")

    # ---------------------------------------------------------------
    # Step 4. Compute the compressed secret key
    # ---------------------------------------------------------------
    # bits_out = (G * bits_in) mod 2
    # Matrix multiplication over GF(2) ensures that each output bit
    # is a linear combination (mod 2) of the input bits.
    vec = np.array(bits_in, dtype=int).reshape(N, 1)
    out = (G @ vec) % 2
    bits_out = out.flatten().tolist()

    # Optional: verify length
    assert len(bits_out) == L, "Output key length mismatch."

    return bits_out, L, G


if __name__ == '__main__':
    # -------------------------------------------------------------------
    # Demo: Simulate Privacy Amplification on a random reconciled key
    # -------------------------------------------------------------------
    N = 1024  # Input key length (number of sifted bits)
    bits_in = [random.randint(0, 1) for _ in range(N)]
    print(f"Input key length N = {N}")
    print(f"Sample of input bits: {bits_in[:16]} ...")

    # Assume the estimated QBER is 5%
    eps = 0.05
    f = 1.1

    # Run privacy amplification
    bits_out, L, G = privacy_amplification(bits_in, eps=eps, f=f)

    print(f"\nFinal key length L = {L}")
    print(f"Compression ratio L/N = {L / N:.3f}")
    print(f"Sample of output bits: {bits_out[:16]} ...")

    # -------------------------------------------------------------------
    # Notes:
    # - The larger the error rate eps, the smaller the final L.
    # - This demonstrates the trade-off between security and key rate.
    # - For large N, FFT-based methods can replace direct matrix
    #   multiplication to reduce computational complexity from O(N^2)
    #   to approximately O(N log N).
    # -------------------------------------------------------------------
