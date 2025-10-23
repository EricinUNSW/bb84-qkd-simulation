import numpy as np
import pickle, os
from pyldpc import encode, decode, get_message

try:
    from pyldpc import get_ldpc
    HAS_GET_LDPC = True
except ImportError:
    HAS_GET_LDPC = False
    from pyldpc import make_ldpc


class LDPCReconciler:
    """LDPC-based error correction for BB84 key reconciliation."""

    def __init__(self, seed: int = 42, maxiter: int = 150, cache_file: str = "ldpc_matrix_cache.pkl"):
        self.seed = seed
        self.maxiter = maxiter
        self.cache_file = cache_file

    def _load_or_build_matrix(self):
        """Load cached LDPC matrix or build a new one."""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "rb") as f:
                    H, G = pickle.load(f)
                    print(f"[LDPC] Loaded cached matrix {H.shape}")
                    return H, G
            except Exception:
                pass

        if HAS_GET_LDPC:
            print("[LDPC] Using built-in 802.11n matrix.")
            H, G = get_ldpc("802.11n")
        else:
            print("[LDPC] Generating new LDPC matrix...")
            H, G = make_ldpc(4800, 3, 6, systematic=True, sparse=True, seed=self.seed)

        with open(self.cache_file, "wb") as f:
            pickle.dump((H, G), f)
        return H, G

    def reconcile(self, alice_bits: dict[int, list[int]], bob_bits: dict[int, list[int]], qber_dict: dict[int, float]):
        print("\n================ FAST LDPC RECONCILIATION ================\n")

        # 1️⃣ Concatenate all sifted bits
        a = np.concatenate([np.array(alice_bits[f], dtype=np.int8) for f in sorted(alice_bits)])
        b = np.concatenate([np.array(bob_bits[f], dtype=np.int8) for f in sorted(bob_bits)])
        n_total = len(a)
        qber_ref = float(np.mean(list(qber_dict.values())))

        print(f"[INFO] Total bits={n_total}, avg QBER={qber_ref:.2%}")
        snr = max(3, 12 * (1 - qber_ref))

        # 2️⃣ Load LDPC matrices
        H, G = self._load_or_build_matrix()
        n_std, k_std = G.shape  # <-- the critical change
        print(f"[INFO] Using LDPC (n={n_std}, k={k_std}), SNR={snr:.2f}")

        # 3️⃣ Split into blocks
        n_blocks = int(np.ceil(n_total / k_std))
        print(f"[INFO] Split into {n_blocks} block(s).")

        decoded_all = []
        errors_total = 0

        for i in range(n_blocks):
            start, end = i * k_std, min((i + 1) * k_std, n_total)
            msg = a[start:end]
            if len(msg) < k_std:
                msg = np.concatenate([msg, np.zeros(k_std - len(msg), dtype=np.int8)])
            print(f"\n[BLOCK {i+1}/{n_blocks}] Encoding {len(msg)} bits...")

            y = encode(G, msg, snr=snr)
            y_noisy = y + np.random.normal(0, 0.3, len(y))

            x_hat = decode(H, y_noisy, snr=snr, maxiter=self.maxiter)
            x_bob = get_message(G, x_hat)

            decoded_all.append(x_bob[: end - start])
            errors = int(np.sum(a[start:end] != x_bob[: end - start]))
            errors_total += errors
            print(f"  → Block {i+1}: errors={errors}/{end - start}")

        decoded_concat = np.concatenate(decoded_all)
        ber = errors_total / n_total

        print(f"\n[RESULT] Total errors={errors_total}/{n_total} ({ber:.3%})")
        print("================ LDPC RECONCILIATION END =================\n")

        return {
            "total_bits": n_total,
            "errors": errors_total,
            "ber": ber,
            "qber_est": qber_ref,
            "snr": snr,
            "decoded_bits": decoded_concat.tolist(),
            "success": errors_total == 0,
        }
