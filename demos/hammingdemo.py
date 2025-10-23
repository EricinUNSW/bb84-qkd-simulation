import random
from itertools import product


def hamming74_encode(block4):
    # Encode 4 data bits into 7 bits (4 data + 3 parity)
    d1, d2, d3, d4 = block4
    p1 = (d1 + d2 + d4) % 2
    p2 = (d1 + d3 + d4) % 2
    p3 = (d2 + d3 + d4) % 2
    return [d1, d2, d3, d4, p1, p2, p3]


def hamming74_syndrome(code7):
    # Compute syndrome bits to detect errors
    d1, d2, d3, d4, p1, p2, p3 = code7
    s1 = (d1 + d2 + d4 + p1) % 2
    s2 = (d1 + d3 + d4 + p2) % 2
    s3 = (d2 + d3 + d4 + p3) % 2
    return s1, s2, s3


def hamming74_correct(code7):
    # Correct single-bit errors based on syndrome
    s1, s2, s3 = hamming74_syndrome(code7)
    syndrome = s1 * 1 + s2 * 2 + s3 * 4
    corrected = code7[:]
    if syndrome != 0:
        corrected[syndrome - 1] ^= 1
    return corrected


def introduce_errors(code7, error_rate=0.05):
    # Flip random bits with given error probability
    noisy = code7[:]
    for i in range(len(noisy)):
        if random.random() < error_rate:
            noisy[i] ^= 1
    return noisy


# === Run demo ===
key_bits = [random.choice([0, 1]) for _ in range(400)]  # original 400-bit key

# Encode with Hamming(7,4)
encoded = []
for i in range(0, len(key_bits), 4):
    encoded.extend(hamming74_encode(key_bits[i:i + 4]))

# Introduce random errors
noisy = introduce_errors(encoded, error_rate=0.05)

# Correct using Hamming
corrected = []
for i in range(0, len(noisy), 7):
    corrected.extend(hamming74_correct(noisy[i:i + 7]))


# Calculate bit error rates
def bit_error_rate(original, received):
    errors = sum(o != r for o, r in zip(original, received))
    return errors / len(original), errors


def hamming74_parity_map():
    # Enumerate all 16 possible 4-bit data blocks
    mapping = {}
    for d1, d2, d3, d4 in product([0, 1], repeat=4):
        # Compute parity bits
        p1 = (d1 + d2 + d4) % 2
        p2 = (d1 + d3 + d4) % 2
        p3 = (d2 + d3 + d4) % 2
        parity = (p1, p2, p3)
        data = (d1, d2, d3, d4)
        # Group by parity
        if parity not in mapping:
            mapping[parity] = []
        mapping[parity].append(data)
    return mapping


ber_before, err_before = bit_error_rate(encoded, noisy)
ber_after, err_after = bit_error_rate(encoded, corrected)

# === Information leakage analysis ===
# Theoretical information-theoretic derivation:
#   - Each 4-bit data block has entropy H(D) = 4 bits (uniform assumption).
#   - 3 parity bits are deterministic functions of D.
#   - Therefore I(D;P) = H(P) = 3 bits.
#   - Remaining uncertainty: H(D|P) = H(D) - I(D;P) = 1 bit.
#   - Leakage ratio = I(D;P) / H(D) = 3/4 = 75%.
#
# This means: for every 4-bit block, revealing 3 parity bits
# leaks 75% of the original information content.

num_blocks = len(encoded) // 7
info_leak_bits = num_blocks * 3  # total parity bits revealed
info_leak_ratio = 3 / 4  # per-block leakage ratio

print("=== Hamming(7,4) Demo Result ===")
print(f"Original key length   : {len(key_bits)} bits")
print(f"Encoded length        : {len(encoded)} bits")
print()
print(f"Before correction     : {err_before} errors, BER = {ber_before:.2%}")
print(f"After correction      : {err_after} errors, BER = {ber_after:.2%}")
print()
print("=== Information-Theoretic Leakage ===")
print(f"Parity bits revealed  : {info_leak_bits} bits")
print(f"Leakage per block     : I(D;P) = 3 bits (out of 4)")
print(f"Leakage ratio         : {info_leak_ratio:.2%}")

# Run and print mapping
parity_map = hamming74_parity_map()

print("=== Hamming(7,4) Data→Parity Mapping ===")
for p, ds in parity_map.items():
    print(f"Parity {p} -> {len(ds)} possible data blocks: {ds}")

"""In classical communication systems, 
the Hamming(7,4) code is typically used as a forward error correction (FEC) scheme: 
the sender encodes data bits into a longer block before transmission, 
so that the receiver can automatically correct errors without additional communication.

However, in the BB84 protocol, such a pre–encoding step is fundamentally impossible. 
The sifted key bits only become known after Alice and Bob perform basis reconciliation and loss filtering. 
In other words, the positions of the surviving bits are not predictable in advance, 
so the sender cannot apply forward error correction at the quantum transmission stage.

The only way to “force” Hamming into BB84 is to take the sifted key afterwards, 
group it into 4-bit blocks, and then generate the 3 parity bits. 
These parity bits must be revealed over the classical channel to allow Bob to perform correction. 
But from an information-theoretic perspective, this disclosure is extremely costly: 
revealing 3 parity bits for each 4-bit block leaks 75% of the original information to a potential eavesdropper. 
As a result, the procedure is nearly equivalent to exposing the raw key in the clear.

Therefore, while implementing Hamming(7,4) in this way can serve as a didactic exercise to 
demonstrate error correction in QKD simulations, it is not a viable method in practice. 
Real QKD systems rely instead on interactive, 
backward error correction protocols (such as Cascade or LDPC-based approaches) 
combined with privacy amplification to ensure security."""