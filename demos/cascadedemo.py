import random
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
matplotlib.use("TkAgg")  # TkAgg backend for interactive plotting


def binary_search_correction(alice_block, bob_block):
    """Locate and correct a single error in a block using binary search."""
    if len(alice_block) == 1:
        return alice_block
    else:
        mid = len(alice_block) // 2
        alice_parity = sum(alice_block[:mid]) % 2
        bob_parity = sum(bob_block[:mid]) % 2
        if alice_parity != bob_parity:
            bob_block[:mid] = binary_search_correction(
                alice_block[:mid], bob_block[:mid]
            )
        else:
            bob_block[mid:] = binary_search_correction(
                alice_block[mid:], bob_block[mid:]
            )
        return bob_block


def cascade_step(alice_bits, bob_bits, error_rate, length_factor):
    """Perform one Cascade iteration (block partition + correction)."""
    n = len(alice_bits)

    # Random permutation
    permutation = list(range(n))
    random.shuffle(permutation)
    alice_bits = [alice_bits[i] for i in permutation]
    bob_bits = [bob_bits[i] for i in permutation]

    # Determine block size
    n_sub = min(int(round(1 / (2 * error_rate))) * length_factor, n)
    n_block = int(np.ceil(n / n_sub))

    # Pad with zeros if necessary
    alice_new = alice_bits + [0] * (n_block * n_sub - n)
    bob_new = bob_bits + [0] * (n_block * n_sub - n)

    # Reshape into blocks
    alice_block = np.array(alice_new).reshape((n_block, n_sub)).T
    bob_block = np.array(bob_new).reshape((n_block, n_sub)).T

    # Parities
    alice_parity = np.sum(alice_block, axis=0) % 2
    bob_parity = np.sum(bob_block, axis=0) % 2
    parity_diff = np.abs(alice_parity - bob_parity)

    # Correct errors via binary search
    for j in range(n_block):
        if parity_diff[j] == 1:
            bob_block[:, j] = binary_search_correction(
                alice_block[:, j].tolist(),
                bob_block[:, j].tolist()
            )

    # Flatten back
    alice_bits_out = alice_block.T.flatten()[:n].tolist()
    bob_bits_out = bob_block.T.flatten()[:n].tolist()

    return alice_bits_out, bob_bits_out


def bit_error_rate(alice_bits, bob_bits):
    """Compute bit error rate and error count."""
    errors = sum(a != b for a, b in zip(alice_bits, bob_bits))
    return errors / len(alice_bits), errors


if __name__ == "__main__":
    N = 8192
    ERROR_RATE = 0.05
    MAX_ITER = 10

    # Generate Alice's bits
    alice_bits = [random.choice([0, 1]) for _ in range(N)]
    # Generate Bob's bits with 10% errors
    bob_bits = [(b ^ 1) if random.random() < ERROR_RATE else b for b in alice_bits]

    residual_ber = []
    residual_errs = []

    # Initial BER before correction
    ber, errs = bit_error_rate(alice_bits, bob_bits)
    residual_ber.append(ber)
    residual_errs.append(errs)

    # Run multiple Cascade iterations
    for it in range(1, MAX_ITER + 1):
        alice_bits, bob_bits = cascade_step(alice_bits, bob_bits, ERROR_RATE, it)
        ber, errs = bit_error_rate(alice_bits, bob_bits)
        residual_ber.append(ber)
        residual_errs.append(errs)
        print(it, ber, errs)

    # Plot results
    plt.figure(figsize=(8, 5))
    plt.plot(range(0, MAX_ITER + 1), residual_ber, marker="o", linestyle="-")
    plt.xlabel("Cascade Iteration")
    plt.ylabel("Residual BER")
    plt.title("Cascade Simulation (N=8192, Initial BER=10%)")
    plt.grid(True)
    plt.show()
