from enum import IntEnum
from typing import List, Dict, Any


class FrameType(IntEnum):
    """
    Enumeration of classical frame types used in BB84 protocol simulation.
    Each type determines the semantic meaning of the frame payload.
    """

    # --- Mask & Basis Reconciliation ---
    BASIS = 0x0  # Basis choice mask (Z=0 / X=1 for each photon position)
    LOSS = 0x1  # Loss mask (0=lost photon / 1=received)
    SIFT = 0x2  # Sift mask (0=discard / 1=keep)
    SAMPLE = 0x3  # Sampling mask (selecting bits for QBER estimation)

    # --- Error Rate Estimation ---
    COMPARE = 0x4  # Compare frame (contains raw sampled bits for QBER check)
    QBER = 0x5  # QBER statistics frame (error_count + sample_count)
    DECISION = 0x6  # Decision frame (continue/abort after QBER estimation)

    # --- Error Correction (LDPC) ---
    LDPC_MATRIX = 0x7  # LDPC matrix ID frame
    LDPC_SYNDROME = 0x8  # LDPC syndrome frame

    # --- Privacy Amplification ---
    PRIVACY = 0x9  # Privacy amplification matrix frame (special 4-4-136 structure)

    # --- Session Finalization ---
    FINAL = 0xA  # Quantum frame finalization / termination marker

    # --- Reserved ---
    EXT = 0xF  # Reserved for future extensions (meta/experimental frames)


class Frame:
    """
    General 144-bit frame utility class.
    - All frames are represented as a list[int] of length 144.
    - Layout: [ qf_id (4) | ftype (4) | segment_id (8) | payload (128) ]
    - qf_id: quantum frame ID (0–15)
    - ftype: frame type (FrameType)
    - segment_id: fragment index (0–63 normally, 0–255 allowed in format)
    - payload: semantics depend on frame type
    """

    FRAME_LEN = 144  # Total frame length in bits
    HEADER_LEN = 16  # Header length (qf_id + ftype + segment_id)
    PAYLOAD_LEN = 128  # Payload length

    # ----------------- Utility Functions -----------------

    @staticmethod
    def _int_to_bits(x: int, width: int) -> List[int]:
        """Convert integer x to a fixed-width list of bits (MSB first)."""
        if x < 0:
            raise ValueError("Integer must be non-negative")
        s = format(x, f'0{width}b')
        return [int(b) for b in s]

    @staticmethod
    def _bits_to_int(bits: List[int]) -> int:
        """Convert list[int] of bits to integer value (MSB first)."""
        if not isinstance(bits, list):
            raise ValueError("bits must be list[int]")
        return int(''.join(str(int(b)) for b in bits), 2)

    @staticmethod
    def validate_payload_bits(payload_bits: List[int]) -> None:
        """Ensure payload_bits is exactly 128 bits of {0,1}."""
        if not isinstance(payload_bits, list) or len(payload_bits) != Frame.PAYLOAD_LEN:
            raise ValueError(f"payload_bits must be a list[int] of length {Frame.PAYLOAD_LEN}")
        for b in payload_bits:
            if b not in (0, 1):
                raise ValueError("payload_bits must only contain 0 or 1")

    @staticmethod
    def validate_frame_bits(frame_bits: List[int]) -> None:
        """Ensure frame_bits is exactly 144 bits of {0,1}."""
        if not isinstance(frame_bits, list):
            raise ValueError("frame_bits must be list[int]")
        if len(frame_bits) != Frame.FRAME_LEN:
            raise ValueError(f"frame_bits must have length {Frame.FRAME_LEN} (got {len(frame_bits)})")
        for b in frame_bits:
            if b not in (0, 1):
                raise ValueError("frame_bits must only contain 0 or 1")

    # ----------------- Frame Construction / Parsing -----------------

    @staticmethod
    def make_frame(qf_id: int, ftype: int, segment_id: int, payload_bits: List[int]) -> List[int]:
        """
        Construct a unified 144-bit frame as list[int].
        - qf_id: 0..15 (4 bits)
        - ftype: 0..15 (4 bits), should be taken from FrameType
        - segment_id: 0..255 (8 bits) — in practice 0..63 covers 8192/128 segments
        - payload_bits: must be exactly 128 bits
        Returns: frame as list[int] of length 144
        """
        if not (0 <= qf_id <= 0xF):
            raise ValueError("qf_id must be in range 0..15")
        if not (0 <= ftype <= 0xF):
            raise ValueError("ftype must be in range 0..15")
        if not (0 <= segment_id <= 0xFF):
            raise ValueError("segment_id must be in range 0..255")
        Frame.validate_payload_bits(payload_bits)

        # Build header: [qf_id | ftype | segment_id]
        header_int = (qf_id << 12) | (ftype << 8) | (segment_id & 0xFF)
        header_bits = Frame._int_to_bits(header_int, Frame.HEADER_LEN)

        # Normalize payload to 0/1
        payload_clean = [0 if int(b) == 0 else 1 for b in payload_bits]

        # Concatenate
        frame = header_bits + payload_clean

        # Validate
        Frame.validate_frame_bits(frame)
        return frame[:]  # Return a copy

    @staticmethod
    def parse_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Parse a 144-bit frame.
        Returns dict: {qf_id:int, ftype:int, segment_id:int, payload:list[int]}
        """
        Frame.validate_frame_bits(frame_bits)
        header_bits = frame_bits[:Frame.HEADER_LEN]
        header_int = Frame._bits_to_int(header_bits)
        qf_id = (header_int >> 12) & 0xF
        ftype = (header_int >> 8) & 0xF
        segment_id = header_int & 0xFF
        payload = frame_bits[Frame.HEADER_LEN:]
        return {"qf_id": qf_id, "ftype": ftype, "segment_id": segment_id, "payload": payload[:]}

    # ----------------- Conversion Helpers -----------------

    @staticmethod
    def bits_to_bitstring(bits: List[int]) -> str:
        """Convert list[int] -> '010101...' string (for logging or export)."""
        if bits is None:
            return ""
        return ''.join(str(int(b)) for b in bits)

    @staticmethod
    def bitstring_to_bits(s: str) -> List[int]:
        """Convert string '0101...' -> list[int]."""
        if not isinstance(s, str):
            raise ValueError("Input must be a string")
        s2 = s.strip()
        return [int(ch) for ch in s2]

    @staticmethod
    def validate_header_consistency(frame_bits: List[int]) -> None:
        """
        Optional: semantic header check.
        For frame_length=8192, segment_id should be 0..63.
        """
        parsed = Frame.parse_frame(frame_bits)
        if not (0 <= parsed["segment_id"] <= 63):
            raise ValueError("segment_id out of range 0..63 — inconsistent with frame_length=8192")

    # ----------------- Mask Frame Generators (Common Pattern) -----------------

    @staticmethod
    def make_mask_frame(qf_id: int, ftype: int, segment_id: int, mask_128: List[int]) -> List[int]:
        """
        Generic mask frame builder.
        Used by BASIS / LOSS / SIFT / SAMPLE (all of which are 128-bit masks).
        """
        return Frame.make_frame(qf_id, ftype, segment_id, mask_128)

    @staticmethod
    def parse_mask_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Generic mask frame parser.
        Returns dict with 'mask' = payload[128].
        """
        parsed = Frame.parse_frame(frame_bits)
        return {
            "qf_id": parsed["qf_id"],
            "ftype": parsed["ftype"],
            "segment_id": parsed["segment_id"],
            "mask": parsed["payload"]
        }

    # ----------------- Specialized Mask Frames -----------------

    # ----------------- Basis Mask Frame (BMF) -----------------
    @staticmethod
    def make_basis_frame(qf_id: int, segment_id: int, bases_128: List[int]) -> List[int]:
        """Generate BASIS frame (0=Z basis, 1=X basis)."""
        return Frame.make_mask_frame(qf_id, int(FrameType.BASIS), segment_id, bases_128)

    @staticmethod
    def parse_basis_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_mask_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.BASIS):
            raise ValueError("Not a BASIS frame")
        return {"qf_id": parsed["qf_id"], "segment_id": parsed["segment_id"], "bases": parsed["mask"]}

    # ----------------- Loss Mask Frame (LMF) -----------------
    @staticmethod
    def make_loss_frame(qf_id: int, segment_id: int, loss_mask_128: List[int]) -> List[int]:
        """Generate LOSS frame (0=lost photon, 1=received)."""
        return Frame.make_mask_frame(qf_id, int(FrameType.LOSS), segment_id, loss_mask_128)

    @staticmethod
    def parse_loss_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_mask_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.LOSS):
            raise ValueError("Not a LOSS frame")
        return {"qf_id": parsed["qf_id"], "segment_id": parsed["segment_id"], "loss_mask": parsed["mask"]}

    # ----------------- Sift Mask Frame (SMF) -----------------
    @staticmethod
    def make_sift_frame(qf_id: int, segment_id: int, sift_mask_128: List[int]) -> List[int]:
        """Generate SIFT frame (0=discard bit, 1=keep bit)."""
        return Frame.make_mask_frame(qf_id, int(FrameType.SIFT), segment_id, sift_mask_128)

    @staticmethod
    def parse_sift_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_mask_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.SIFT):
            raise ValueError("Not a SIFT frame")
        return {"qf_id": parsed["qf_id"], "segment_id": parsed["segment_id"], "sift_mask": parsed["mask"]}

    # ----------------- BER Sample Frame (BSF) -----------------
    @staticmethod
    def make_sample_frame(qf_id: int, segment_id: int, sample_mask_128: List[int]) -> List[int]:
        """Generate SAMPLE frame (1=selected for sampling, 0=not selected)."""
        return Frame.make_mask_frame(qf_id, int(FrameType.SAMPLE), segment_id, sample_mask_128)

    @staticmethod
    def parse_sample_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_mask_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.SAMPLE):
            raise ValueError("Not a SAMPLE frame")
        return {"qf_id": parsed["qf_id"], "segment_id": parsed["segment_id"], "sample_mask": parsed["mask"]}

    # ----------------- Sample Compare Frame (SCF) -----------------
    @staticmethod
    def make_scf_frame(qf_id: int, segment_id: int, sample_bits_128: List[int]) -> List[int]:
        """
        Build a Sample Compare Frame (ftype = 0x4).
        - qf_id: quantum frame ID (0..15)
        - segment_id: 1..4 (each covers 128 bits, total 512 bits when combined)
        - sample_bits_128: list of 128 raw sampled bits (0/1)
        """
        if not (1 <= segment_id <= 4):
            raise ValueError("SCF segment_id must be in 1..4")
        Frame.validate_payload_bits(sample_bits_128)
        return Frame.make_frame(qf_id, int(FrameType.COMPARE), segment_id, sample_bits_128)

    @staticmethod
    def parse_scf_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Parse a Sample Compare Frame (ftype = 0x4).
        Returns:
        {
            "qf_id": int,
            "segment_id": int,
            "samples": List[int] (128 bits)
        }
        """
        parsed = Frame.parse_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.COMPARE):
            raise ValueError("Not a SCF frame")
        return {
            "qf_id": parsed["qf_id"],
            "segment_id": parsed["segment_id"],
            "samples": parsed["payload"]
        }

    # ----------------- QBER Frame (QBF) -----------------
    @staticmethod
    def make_qber_frame(qf_id: int, error_count: int, sample_count: int) -> List[int]:
        """
        Build a QBER frame (ftype = 0x5).
        - qf_id: quantum frame ID (0..15)
        - error_count: 0..65535
        - sample_count: 0..65535
        - segment_id: always 0
        Payload format:
        [0-15]   error_count (16-bit unsigned int)
        [16-31]  sample_count (16-bit unsigned int)
        [32-127] reserved (zeros)
        """
        if not (0 <= error_count <= 0xFFFF):
            raise ValueError("error_count must be 0..65535")
        if not (0 <= sample_count <= 0xFFFF):
            raise ValueError("sample_count must be 0..65535")

        error_bits = Frame._int_to_bits(error_count, 16)
        sample_bits = Frame._int_to_bits(sample_count, 16)
        reserved = [0] * (Frame.PAYLOAD_LEN - 32)

        payload = error_bits + sample_bits + reserved
        return Frame.make_frame(qf_id, int(FrameType.QBER), 0, payload)

    @staticmethod
    def parse_qber_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.QBER):
            raise ValueError("Not a QBER frame")
        payload = parsed["payload"]

        error_count = Frame._bits_to_int(payload[0:16])
        sample_count = Frame._bits_to_int(payload[16:32])
        return {
            "qf_id": parsed["qf_id"],
            "error_count": error_count,
            "sample_count": sample_count
        }

    # ----------------- Keep-Drop Decision Frame (KD2F) -----------------
    @staticmethod
    def make_decision_frame(qf_id: int, keep: bool) -> List[int]:
        """
        Build a DECISION frame (ftype = 0x6).
        - qf_id: quantum frame ID (0..15)
        - keep: True = KEEP, False = DROP
        Payload format:
        [0-31]   zeros
        [32-63]  all-0 or all-1
        [64-95]  complement of [32-63]
        [96-127] zeros
        """
        prefix = [0] * 32
        suffix = [0] * 32

        if keep:
            first_half = [0] * 32
            second_half = [1] * 32
        else:
            first_half = [1] * 32
            second_half = [0] * 32

        payload = prefix + first_half + second_half + suffix
        return Frame.make_frame(qf_id, int(FrameType.DECISION), 0, payload)

    @staticmethod
    def parse_decision_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_frame(frame_bits)
        if parsed["ftype"] != int(FrameType.DECISION):
            raise ValueError("Not a DECISION frame")
        payload = parsed["payload"]

        prefix = payload[0:32]
        first_half = payload[32:64]
        second_half = payload[64:96]
        suffix = payload[96:128]

        # Validate structure
        if any(prefix) or any(suffix):
            decision = "INVALID"
        elif all(b == 0 for b in first_half) and all(b == 1 for b in second_half):
            decision = "KEEP"
        elif all(b == 1 for b in first_half) and all(b == 0 for b in second_half):
            decision = "DROP"
        else:
            decision = "INVALID"

        return {
            "qf_id": parsed["qf_id"],
            "decision": decision
        }

    # ----------------- Error Correction Frame (ECF) -----------------
    # ----------------- LDPC Matrix Frame -----------------

    @staticmethod
    def make_ldpc_matrix_frame(qf_id: int, segment_id: int, matrix: List[List[int]]) -> List[int]:
        """
        Build an LDPC Matrix frame (ftype = 0x7).
        - qf_id: quantum frame ID (0..15)
        - segment_id: which LDPC matrix (can be 0 if single matrix)
        - matrix: 7x17 binary matrix (7 rows, 17 columns each)

        Payload format (128 bits total):
        [0-118]  flattened 7x17 matrix, row-wise
        [119-127] reserved (zeros)
        """
        if len(matrix) != 7 or any(len(row) != 17 for row in matrix):
            raise ValueError("LDPC matrix must be 7x17")

        flat_bits = [b for row in matrix for b in row]  # 7 rows × 17 bits = 119 bits
        payload = flat_bits + [0] * (128 - 119)  # pad to 128 bits

        return Frame.make_frame(qf_id, 0x7, segment_id, payload)

    @staticmethod
    def parse_ldpc_matrix_frame(frame_bits: List[int]) -> Dict[str, Any]:
        parsed = Frame.parse_frame(frame_bits)
        if parsed["ftype"] != 0x7:
            raise ValueError("Not an LDPC Matrix frame")

        payload = parsed["payload"][:119]  # only first 119 bits are real
        matrix = [payload[i * 17:(i + 1) * 17] for i in range(7)]  # reconstruct 7 rows × 17 columns

        return {
            "qf_id": parsed["qf_id"],
            "segment_id": parsed["segment_id"],
            "matrix": matrix
        }

    # ----------------- LDPC Syndrome Frame -----------------

    @staticmethod
    def make_ldpc_syndrome_frame(
            qf_id: int, segment_id: int, syndromes: List[List[int]]
    ) -> List[int]:
        """
        Build an LDPC Syndrome frame (ftype = 0x8).
        - qf_id: quantum frame ID (0..15) -> 4 bits
        - segment_id: which syndrome segment (0..15) -> 4 bits
        - syndromes: list of syndrome groups, each 7 bits long, up to 18 groups
        Frame layout (144 bits total):
        [0-3]     qf_id
        [4-7]     ftype = 0x8
        [8-11]    segment_id (0..15)
        [12-143]  payload (132 bits):
            [0-125]   up to 18 groups of 7 bits each (row-wise concatenation)
            [126-131] truncation count (6-bit unsigned int, number of valid groups)
            [132-131] reserved (fill with zeros, 132 bits total)
        """
        if not (0 <= qf_id <= 0xF):
            raise ValueError("qf_id must be 0..15")
        if not (0 <= segment_id <= 0xF):
            raise ValueError("segment_id must be 0..15")
        if not (1 <= len(syndromes) <= 18):
            raise ValueError("syndromes must contain 1..18 groups")

        # Flatten syndrome groups (each 7 bits)
        flat_bits = []
        for group in syndromes:
            if len(group) != 7 or any(b not in (0, 1) for b in group):
                raise ValueError("Each syndrome group must be exactly 7 bits")
            flat_bits.extend(group)

        # Pad to 18 groups
        needed_bits = 18 * 7
        flat_bits += [0] * (needed_bits - len(flat_bits))

        # Truncation count (6 bits)
        trunc_count_bits = Frame._int_to_bits(len(syndromes), 6)

        # Compose payload (132 bits)
        payload = flat_bits[:126] + trunc_count_bits
        if len(payload) != 132:
            raise RuntimeError("Payload must be 132 bits")

        # Build header manually (4 + 4 + 4 = 12 bits)
        qf_bits = Frame._int_to_bits(qf_id, 4)
        ftype_bits = Frame._int_to_bits(0x8, 4)
        seg_bits = Frame._int_to_bits(segment_id, 4)

        frame_bits = qf_bits + ftype_bits + seg_bits + payload
        if len(frame_bits) != 144:
            raise RuntimeError("LDPC Syndrome frame must be 144 bits total")

        return frame_bits

    @staticmethod
    def parse_ldpc_syndrome_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Parse an LDPC Syndrome frame (ftype = 0x8).
        Return dict with qf_id, segment_id, syndromes, trunc_count.
        """
        if len(frame_bits) != 144:
            raise ValueError("Frame must be 144 bits")

        qf_id = Frame._bits_to_int(frame_bits[0:4])
        ftype = Frame._bits_to_int(frame_bits[4:8])
        segment_id = Frame._bits_to_int(frame_bits[8:12])
        payload = frame_bits[12:]

        if ftype != 0x8:
            raise ValueError("Not an LDPC Syndrome frame")

        # Extract groups
        groups = []
        for i in range(18):
            group_bits = payload[i * 7:(i + 1) * 7]
            groups.append(group_bits)

        trunc_count = Frame._bits_to_int(payload[126:132])
        valid_groups = groups[:trunc_count]

        return {
            "qf_id": qf_id,
            "segment_id": segment_id,
            "syndromes": valid_groups,
            "trunc_count": trunc_count
        }

    # ----------------- Privacy Amplification Frame (PAF) -----------------
    @staticmethod
    def make_privacy_frame(qf_id: int, matrix: List[List[int]]) -> List[int]:
        """
        Build a Privacy Amplification Frame (special structure: 4-4-136).
        - qf_id: quantum frame ID (0..15)
        - ftype: fixed = 0x9
        - matrix: 8x17 binary matrix (list of 8 rows, each of length 17)
        Payload = 136 bits, row-major flattening.
        """
        # Validate qf_id
        if not (0 <= qf_id <= 0xF):
            raise ValueError("qf_id must be 0..15")

        # Validate matrix
        if not (isinstance(matrix, list) and len(matrix) == 8):
            raise ValueError("matrix must be a list of 8 rows")
        for row in matrix:
            if not (isinstance(row, list) and len(row) == 17):
                raise ValueError("each row must be length 17")
            for b in row:
                if b not in (0, 1):
                    raise ValueError("matrix entries must be 0 or 1")

        # Flatten matrix row-major
        payload = [b for row in matrix for b in row]  # 136 bits
        if len(payload) != 136:
            raise RuntimeError("Privacy amplification payload must be 136 bits")

        # Build header (only qf_id + ftype, 8 bits total)
        header_bits = Frame._int_to_bits((qf_id << 4) | 0x9, 8)

        # Concatenate header + payload = 144 bits
        frame = header_bits + payload
        if len(frame) != 144:
            raise RuntimeError("Generated privacy amplification frame length != 144")

        return frame

    @staticmethod
    def parse_privacy_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Parse a Privacy Amplification Frame (special 4-4-136 structure).
        Returns: {qf_id:int, ftype:int, matrix: List[List[int]]}
        """
        if not isinstance(frame_bits, list) or len(frame_bits) != 144:
            raise ValueError("frame_bits must be a list[int] of length 144")

        header_bits = frame_bits[:8]
        payload = frame_bits[8:]

        header_val = Frame._bits_to_int(header_bits)
        qf_id = (header_val >> 4) & 0xF
        ftype = header_val & 0xF

        if ftype != 0x9:
            raise ValueError("Not a Privacy Amplification frame")

        if len(payload) != 136:
            raise RuntimeError("Privacy amplification payload must be 136 bits")

        # Reconstruct 8x17 matrix
        matrix = [payload[i * 17:(i + 1) * 17] for i in range(8)]

        return {"qf_id": qf_id, "ftype": ftype, "matrix": matrix}

    # ----------------- Finalization Frame (0xA) -----------------

    @staticmethod
    def make_final_frame(qf_id: int) -> List[int]:
        """
        Build a FINAL frame (ftype = 0xA).
        - qf_id: quantum frame ID (0..15)
        - ftype: 0xA
        - Payload: 136 bits with redundancy pattern:
          [0–67]   = all-1
          [68–135] = all-0
        """
        if not (0 <= qf_id <= 0xF):
            raise ValueError("qf_id must be 0..15")

        prefix = [1] * 68
        suffix = [0] * 68
        payload = prefix + suffix  # 136 bits

        # Build header (8 bits = qf_id(4) + ftype(4))
        header_bits = Frame._int_to_bits((qf_id << 4) | 0xA, 8)

        frame = header_bits + payload
        if len(frame) != 144:
            raise RuntimeError("Final frame must be exactly 144 bits")
        return frame

    @staticmethod
    def parse_final_frame(frame_bits: List[int]) -> Dict[str, Any]:
        """
        Parse a FINAL frame.
        Returns: {qf_id:int, ftype:int, valid:bool}
        - valid=True if payload matches [68 ones + 68 zeros]
        """
        if not isinstance(frame_bits, list) or len(frame_bits) != 144:
            raise ValueError("frame_bits must be list[int] of length 144")

        header_bits = frame_bits[:8]
        payload = frame_bits[8:]

        header_val = Frame._bits_to_int(header_bits)
        qf_id = (header_val >> 4) & 0xF
        ftype = header_val & 0xF

        if ftype != 0xA:
            raise ValueError("Not a FINAL frame")

        prefix = payload[:68]
        suffix = payload[68:]
        valid = all(b == 1 for b in prefix) and all(b == 0 for b in suffix)

        return {"qf_id": qf_id, "ftype": ftype, "valid": valid}
