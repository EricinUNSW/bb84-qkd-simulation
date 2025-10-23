import numpy as np
import matplotlib
import matplotlib.pyplot as plt

matplotlib.use('TkAgg')


# -------- Task 1 --------
def task1_alice(bit_length=1024):
    # Alice generates random bits and random bases (0: rectilinear, 1: diagonal)
    bits_out = np.random.randint(0, 2, bit_length)
    basis_choices = np.random.randint(0, 2, bit_length)
    # Represent the outgoing quantum "state" as (bit, basis)
    states_out = [(int(b), int(base)) for b, base in zip(bits_out, basis_choices)]
    print(f"[Task1] Generated {bit_length} bits.")
    return bits_out, states_out, basis_choices


# -------- Task 2 (fix variable names to reflect current state) --------
def task2_bob(states_in):
    bit_length = len(states_in)
    bob_basis = np.random.randint(0, 2, bit_length)
    measured_bits = np.zeros(bit_length, dtype=int)
    for i, (state_bit, state_basis) in enumerate(states_in):
        # Bob measures the *incoming* state in his chosen basis
        if bob_basis[i] == state_basis:
            measured_bits[i] = state_bit
        else:
            measured_bits[i] = np.random.randint(0, 2)  # random outcome in wrong basis
    print(f"[Task2] Measurement done for {bit_length} bits.")
    return measured_bits, bob_basis


# -------- Task 3 --------
def task3_sifting_and_error(bits_alice, bits_bob, basis_alice, basis_bob):
    mask = (basis_alice == basis_bob)
    sifted_a = bits_alice[mask]
    sifted_b = bits_bob[mask]
    errors = int(np.sum(sifted_a != sifted_b))
    qber = errors / len(sifted_a) if len(sifted_a) else 0.0
    print(f"[Task3] Sifted {len(sifted_a)} bits, QBER={qber:.2%}")
    return sifted_a, sifted_b, qber


# -------- Eve intercept-resend (correct model) --------
def eve_intercept_resend(states, eta):
    """
    Intercept a fraction 'eta' of positions:
    - Eve chooses a random basis.
    - If Eve's basis matches Alice's basis, she forwards the same bit (no disturbance).
    - If not, her measurement randomizes the bit; she forwards that random bit in her basis.
    """
    n = len(states)
    m = int(round(eta * n))
    idx = np.random.choice(n, size=m, replace=False)  # choose random positions
    states = list(states)  # make it mutable
    for i in idx:
        a_bit, a_basis = states[i]
        e_basis = np.random.randint(0, 2)
        if e_basis == a_basis:
            e_bit = a_bit  # no disturbance if bases match
        else:
            e_bit = np.random.randint(0, 2)  # randomized by wrong-basis measurement
        states[i] = (e_bit, e_basis)  # Eve resends in her basis
    return states


# -------- Task 4 (plot with theory line ε = η/4) --------
def task4_eve_intercept(bit_length=1024, repeats=5):
    etas = np.linspace(0, 1, 11)
    qbers = []

    for eta in etas:
        qber_runs = []
        for _ in range(repeats):
            bits_alice, states, basis_alice = task1_alice(bit_length)
            states_after_eve = eve_intercept_resend(states, eta)
            bits_bob, basis_bob = task2_bob(states_after_eve)
            _, _, qber = task3_sifting_and_error(bits_alice, bits_bob, basis_alice, basis_bob)
            qber_runs.append(qber)
        qbers.append(np.mean(qber_runs))

    plt.figure(figsize=(7, 5))
    plt.plot(etas, qbers, marker='o', label='Simulated QBER')
    plt.plot(etas, 0.25 * etas, linestyle='--', label='Expected ε = η/4')
    plt.xlabel("Interception ratio (η)")
    plt.ylabel("Error rate (ε)")
    plt.title("QBER vs Interception Ratio (BB84, intercept-resend)")
    plt.grid(True)
    plt.legend()
    plt.show()


# -------- Task 8: Secret Key Rate vs QBER --------
def binary_entropy(eps):
    """Binary entropy function H2(ε) = -εlog2ε - (1−ε)log2(1−ε)."""
    eps = np.clip(eps, 1e-12, 1 - 1e-12)
    return -eps * np.log2(eps) - (1 - eps) * np.log2(1 - eps)


def secret_key_rate(eps, f=1.2):
    """
    Compute secret key rate R = k/n for BB84.
    For simplicity, assume I_AE = H2(ε), hence:
      R = 1 - f(ε)·H2(ε) - H2(ε)
    Abort the protocol if ε > 0.1.
    """
    if eps > 0.1:
        return 0.0
    H = binary_entropy(eps)
    return max(0.0, 1 - f * H - H)


def task8_secret_key_rate_demo():
    """Plot key rate R vs QBER ε."""
    epsilons = np.linspace(0, 0.15, 100)
    rates = [secret_key_rate(e) for e in epsilons]

    plt.figure(figsize=(7, 5))
    plt.plot(epsilons, rates, label=r"$R = k/n$")
    plt.axvline(0.1, color='r', linestyle='--', label="abort threshold ε=0.1")
    plt.xlabel("Quantum Bit Error Rate ε")
    plt.ylabel("Secret key rate k/n (bits per qubit)")
    plt.title("BB84 Secret Key Rate vs QBER (Cascade, f=1.2)")
    plt.grid(True)
    plt.legend()
    plt.show()


# -------- Combined run (Task 4 + Task 8) --------
if __name__ == "__main__":
    np.random.seed(42)  # reproducibility
    task4_eve_intercept(bit_length=1024, repeats=5)
    task8_secret_key_rate_demo()
