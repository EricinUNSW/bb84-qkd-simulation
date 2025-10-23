from protocolsupport.classicalsupport import Frame


class ClassicalTransmitter:
    def __init__(self, name: str):
        self.name = name

        # === Core storage for classical data (per quantum frame) ===
        self.bases = []           # Measurement bases (Alice or Bob)
        self.loss = []            # Loss mask from channel
        self.sift_mask = []       # Sift mask (agreement on bases/loss)
        self.sample_mask = []     # Sampling mask for QBER
        self.sample_bits = []     # Sampled bits for QBER
        self.qber = None          # Computed QBER value (float or None)
        self.ldpc_matrix = []     # LDPC parity-check matrix
        self.ldpc_syndrome = []   # LDPC syndrome (list of 7-bit groups)
        self.pa_matrix = []       # Privacy Amplification (PA) matrix

    def reset(self):
        self.bases = []
        self.loss = []
        self.sift_mask = []
        self.sample_mask = []
        self.sample_bits = []
        self.qber = None
        self.ldpc_matrix = []
        self.ldpc_syndrome = []
        self.pa_matrix = []

    # =======================================================================
    # === Loader functions (called in correct order of the protocol) ========
    # =======================================================================

    def load_quantum_metadata(self, bases: list[int], loss: list[int]):
        """
        Load classical metadata from quantum transmission stage.
        - bases: list of measurement bases (0/1 per photon).
        - loss : list of loss indicators (1=received, 0=lost).
        """
        self.bases = bases
        self.loss = loss

    def load_sift_results(self, sift_mask: list[int]):
        """
        Load sift mask after basis and loss reconciliation.
        - sift_mask: list of 0/1 flags, indicating valid sifted bits.
        """
        self.sift_mask = sift_mask

    def load_sampling_mask(self, sample_mask: list[int]):
        """
        Load sampling mask for QBER estimation.
        - sample_mask: list of 0/1 flags, aligned with sifted bits.
        """
        self.sample_mask = sample_mask

    def load_sampling_bits(self, sample_bits: list[int]):
        """
        Load extracted sample bits for QBER comparison.
        - sample_bits: list of bits selected by the sample mask.
        """
        self.sample_bits = sample_bits

    def load_qber_result(self, qber_value: float):
        """
        Load computed QBER value (after sample comparison).
        - qber_value: float in [0,1], error rate between Alice and Bob.
        """
        self.qber = qber_value

    def load_ldpc_matrix(self, matrix: list[list[int]]):
        """
        Load LDPC parity-check matrix (for error correction).
        - matrix: 2D list, typically 7x17 binary matrix.
        """
        self.ldpc_matrix = matrix

    def load_ldpc_syndrome(self, syndromes: list[list[int]]):
        """
        Load LDPC syndrome bits computed from sifted key.
        - syndromes: list of 7-bit groups, may be segmented later.
        """
        self.ldpc_syndrome = syndromes

    def load_pa_matrix(self, matrix: list[list[int]]):
        """
        Load Privacy Amplification (PA) matrix for final compression.
        - matrix: binary matrix (e.g., 8x17) defining hash mapping.
        """
        self.pa_matrix = matrix

    # =======================================================================
    # === Frame generators (unchanged, but now read from loaded attributes) ==
    # =======================================================================

    def make_basis_frame(self, qf_id: int, segment_id: int):
        """Generate BASIS frame from stored bases (128 bits per segment)."""
        start = segment_id * 128
        end = (segment_id + 1) * 128
        return Frame.make_basis_frame(qf_id, segment_id, self.bases[start:end])

    def make_loss_frame(self, qf_id: int, segment_id: int):
        """Generate LOSS frame from stored loss mask (128 bits per segment)."""
        start = segment_id * 128
        end = (segment_id + 1) * 128
        return Frame.make_loss_frame(qf_id, segment_id, self.loss[start:end])

    def make_sift_frame(self, qf_id: int, segment_id: int):
        """Generate SIFT frame from stored sift mask (128 bits per segment)."""
        start = segment_id * 128
        end = (segment_id + 1) * 128
        return Frame.make_sift_frame(qf_id, segment_id, self.sift_mask[start:end])

    def make_sample_frame(self, qf_id: int, segment_id: int):
        """
        Generate SAMPLE frame from stored sample mask.
        Must be called after load_sampling_mask().
        """
        if not self.sample_mask:
            raise RuntimeError("Sample mask not loaded")

        start = segment_id * 128
        end = (segment_id + 1) * 128
        if len(self.sample_mask) < end:
            self.sample_mask.extend([0] * (end - len(self.sample_mask)))

        return Frame.make_sample_frame(qf_id, segment_id, self.sample_mask[start:end])

    def make_compare_frame(self, qf_id: int, segment_id: int):
        """
        Build COMPARE frame from sampled sifted bits.
        - segment_id: 1..4 (each covers 128 bits, total 512).
        """
        start = (segment_id - 1) * 128
        end = start + 128
        chunk = self.sample_bits[start:end]
        return Frame.make_scf_frame(qf_id, segment_id, chunk)

    @staticmethod
    def make_qber_frame(qf_id: int, error_count: int, sample_count: int):
        """Build a QBER statistics frame (errors vs sample size)."""
        return Frame.make_qber_frame(qf_id, error_count, sample_count)

    @staticmethod
    def make_decision_frame(qf_id: int, keep: bool):
        """Build a DECISION frame indicating whether to keep or drop the key."""
        return Frame.make_decision_frame(qf_id, keep)

    def make_ldpc_matrix_frame(self, qf_id: int):
        """Build an LDPC Matrix frame from stored parity-check matrix."""
        return Frame.make_ldpc_matrix_frame(qf_id, 0, self.ldpc_matrix)

    def make_ldpc_syndrome_frame(self, qf_id: int, segment_id: int):
        """
        Build an LDPC Syndrome frame.
        Each frame can carry up to 18 groups of 7 bits.
        """
        groups_per_frame = 18
        start = segment_id * groups_per_frame
        end = (segment_id + 1) * groups_per_frame
        chunk = self.ldpc_syndrome[start:end]
        if not chunk:
            raise ValueError(f"No LDPC syndrome data for segment {segment_id}")
        for g in chunk:
            if len(g) != 7:
                raise ValueError("Each LDPC syndrome group must be 7 bits")
        return Frame.make_ldpc_syndrome_frame(qf_id, segment_id, chunk)

    def make_privacy_amplification_frame(self, qf_id: int):
        """Build a Privacy Amplification frame from stored PA matrix."""
        return Frame.make_privacy_frame(qf_id, self.pa_matrix)
