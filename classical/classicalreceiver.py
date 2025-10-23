from protocolsupport.classicalsupport import Frame


class ClassicalReceiver:
    def __init__(self, name: str):
        self.name = name

        # Storage: one list per quantum frame (indexed by qf_id)
        self.bases = []          # list[list[int]] : received BASIS sequences
        self.loss = []           # list[list[int]] : received LOSS masks
        self.sift_mask = []      # list[list[int]] : received SIFT masks
        self.sample_mask = []    # list[list[int]] : received SAMPLE masks
        self.sample_bits = []    # list[list[int]] : received COMPARE samples
        self.qber_info = None    # int : parsed QBER results
        self.decisions = None    # bool : KEEP / DROP decisions
        self.ldpc_matrix = []    # list[list[list[int]]] : LDPC matrices (per qf_id)
        self.ldpc_syndrome = []  # list[list[list[int]]] : LDPC syndromes (per qf_id)
        self.pa_matrix = []      # list[list[list[int]]] : PA matrices (per qf_id)

    """____________________ Classical Protocol Receive Functions ____________________"""

    # ===== Mask Frame Receivers =====

    def receive_basis_frame(self, frame_bits: list[int]):
        """
        Receive and store a BASIS frame.
        - Parse frame bits into bases (128 bits per segment).
        - Store into self.bases[qf_id].
        """
        parsed = Frame.parse_basis_frame(frame_bits)
        qf_id, seg_id, bases = parsed["qf_id"], parsed["segment_id"], parsed["bases"]

        while len(self.bases) <= qf_id:
            self.bases.append([])

        start = seg_id * 128
        end = start + len(bases)

        if len(self.bases[qf_id]) < end:
            self.bases[qf_id].extend([0] * (end - len(self.bases[qf_id])))

        self.bases[qf_id][start:end] = bases

    def receive_loss_frame(self, frame_bits: list[int]):
        """
        Receive and store a LOSS frame.
        - Parse frame bits into loss mask (128 bits per segment).
        - Store into self.loss[qf_id].
        """
        parsed = Frame.parse_loss_frame(frame_bits)
        qf_id, seg_id, loss = parsed["qf_id"], parsed["segment_id"], parsed["loss_mask"]

        while len(self.loss) <= qf_id:
            self.loss.append([])

        start = seg_id * 128
        end = start + len(loss)

        if len(self.loss[qf_id]) < end:
            self.loss[qf_id].extend([0] * (end - len(self.loss[qf_id])))

        self.loss[qf_id][start:end] = loss

    def receive_sift_frame(self, frame_bits: list[int]):
        """
        Receive and store a SIFT frame.
        - Parse frame bits into sift mask (128 bits per segment).
        - Store into self.sift_mask[qf_id].
        """
        parsed = Frame.parse_sift_frame(frame_bits)
        qf_id, seg_id, mask = parsed["qf_id"], parsed["segment_id"], parsed["sift_mask"]

        while len(self.sift_mask) <= qf_id:
            self.sift_mask.append([])

        start = seg_id * 128
        end = start + len(mask)

        if len(self.sift_mask[qf_id]) < end:
            self.sift_mask[qf_id].extend([0] * (end - len(self.sift_mask[qf_id])))

        self.sift_mask[qf_id][start:end] = mask

    def receive_sample_frame(self, frame_bits: list[int]):
        """
        Receive and store a SAMPLE frame.
        - Parse frame bits into sample mask (128 bits per segment).
        - Store into self.sample_mask[qf_id].
        """
        parsed = Frame.parse_sample_frame(frame_bits)
        qf_id, seg_id, mask = parsed["qf_id"], parsed["segment_id"], parsed["sample_mask"]

        while len(self.sample_mask) <= qf_id:
            self.sample_mask.append([])

        start = seg_id * 128
        end = start + len(mask)

        self.sample_mask[qf_id][start:end] = mask

    # ===== Non-Mask Frame Receivers =====

    def receive_compare_frame(self, frame_bits: list[int]):
        """
        Receive and store a COMPARE frame.
        - Parse frame bits into compared sample bits (128 bits per segment).
        - Store into self.sample_bits[qf_id].
        """
        parsed = Frame.parse_scf_frame(frame_bits)
        qf_id, seg_id, samples = parsed["qf_id"], parsed["segment_id"], parsed["samples"]

        while len(self.sample_bits) <= qf_id:
            self.sample_bits.append([])

        start = (seg_id - 1) * 128
        end = start + len(samples)

        if len(self.sample_bits[qf_id]) < end:
            self.sample_bits[qf_id].extend([0] * (end - len(self.sample_bits[qf_id])))

        self.sample_bits[qf_id][start:end] = samples

    def receive_qber_frame(self, frame_bits: list[int]):
        """
        Receive and store a QBER frame.
        - Parse into {error_count, sample_count}.
        - Store as dict into self.qber_info[qf_id].
        """
        parsed = Frame.parse_qber_frame(frame_bits)
        qf_id = parsed["qf_id"]

        while len(self.qber_info) <= qf_id:
            self.qber_info.append(None)

        self.qber_info[qf_id] = {
            "error_count": parsed["error_count"],
            "sample_count": parsed["sample_count"]
        }

    def receive_decision_frame(self, frame_bits: list[int]):
        """
        Receive and store a DECISION frame.
        - Parse KEEP/DROP decision.
        - Store into self.decisions[qf_id].
        """
        parsed = Frame.parse_decision_frame(frame_bits)
        qf_id, decision = parsed["qf_id"], parsed["decision"]

        self.decisions = decision

    def receive_ldpc_matrix_frame(self, frame_bits: list[int]):
        """
        Receive and store an LDPC MATRIX frame.
        - Parse into a 7x17 binary matrix.
        - Store into self.ldpc_matrix[qf_id].
        """
        parsed = Frame.parse_ldpc_matrix_frame(frame_bits)
        qf_id, matrix = parsed["qf_id"], parsed["matrix"]

        while len(self.ldpc_matrix) <= qf_id:
            self.ldpc_matrix.append([])

        self.ldpc_matrix[qf_id] = matrix

    def receive_ldpc_syndrome_frame(self, frame_bits: list[int]):
        """
        Receive and store an LDPC SYNDROME frame.
        - Parse into list of 7-bit groups.
        - Store (append) into self.ldpc_syndrome[qf_id].
        """
        parsed = Frame.parse_ldpc_syndrome_frame(frame_bits)
        qf_id, seg_id, syndromes = parsed["qf_id"], parsed["segment_id"], parsed["syndromes"]

        while len(self.ldpc_syndrome) <= qf_id:
            self.ldpc_syndrome.append([])

        # Append segment-wise
        self.ldpc_syndrome[qf_id].append((seg_id, syndromes))

    def receive_pa_frame(self, frame_bits: list[int]):
        """
        Receive and store a Privacy Amplification (PA) frame.
        - Parse into 8x17 binary matrix.
        - Store into self.pa_matrix[qf_id].
        """
        parsed = Frame.parse_privacy_frame(frame_bits)
        qf_id, matrix = parsed["qf_id"], parsed["matrix"]

        while len(self.pa_matrix) <= qf_id:
            self.pa_matrix.append([])

        self.pa_matrix[qf_id] = matrix
