import numpy as np
from numpy.fft import fft, ifft


class PrivacyAmplifier:
    """
    Fast Toeplitz-based Privacy Amplification using FFT convolution.
    Realistic and scalable up to 10^6 bits in seconds.
    """

    def __init__(self, compression_ratio: float = 0.5, seed: int = 42):
        self.compression_ratio = compression_ratio
        self.seed = seed

    def amplify(self, key_bits: list[int]) -> np.ndarray:
        """
        Perform privacy amplification with Toeplitz hashing via FFT.

        Parameters
        ----------
        key_bits : list[int]
            Input reconciled key bits (0/1).

        Returns
        -------
        np.ndarray
            Final compressed secure key bits (0/1).
        """
        key = np.array(key_bits, dtype=np.int8)
        n = len(key)
        m = int(n * self.compression_ratio)
        print(f"[PA] Toeplitz FFT-based privacy amplification {n} → {m} bits")

        rng = np.random.default_rng(self.seed)
        first_col = rng.integers(0, 2, size=m)
        first_row = rng.integers(0, 2, size=n)

        # Concatenate reversed first_col (excluding the first element) with first_row
        h = np.concatenate([first_col[::-1][:-1], first_row])

        # Perform circular convolution using FFT (mod 2 arithmetic)
        conv_result = np.round(ifft(fft(h) * fft(key, len(h)))).astype(np.int8) % 2

        # Extract m valid bits
        secure_key = conv_result[m - 1: m - 1 + m] % 2
        print(f"[PA] Completed → {m} bits output.")
        return secure_key


# === Independent Test ===
if __name__ == "__main__":
    np.random.seed(0)
    bits = np.random.randint(0, 2, 50000)  # 50k-bit test
    pa = PrivacyAmplifier(0.6)
    key = pa.amplify(bits)
    print(f"\n=== Test Summary ===")
    print(f"Input bits : {len(bits)}")
    print(f"Output bits: {len(key)}")
    print(f"First 64 bits: {''.join(map(str, key[:64]))}")
