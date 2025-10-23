from quantum.quantumtransceiver import Transceiver
from classical.classicaltransmitter import ClassicalTransmitter
from classical.classicalreceiver import ClassicalReceiver
import random


class Alice:
    def __init__(self):
        self.transceiver = Transceiver("alice")
        self.receiver = ClassicalReceiver("alice")
        self.transmitter = ClassicalTransmitter("alice")

        self.sifted_bits = {}
        self.sift_mask = {}

        self.sample_mask = {}
        self.sample_bits = {}
        self.qber = {}
        self.keep = []
        self.errors = []
        self.before_crc_bits = {}

    def quantum_stage(self):
        self.transceiver.reset_send()
        self.transceiver.photon_frame_generator()
        return self.transceiver.quantum_send()

    """_________________________SIFT_STAGE_________________________"""

    def bases(self):
        basis = []
        loss = []
        for b in self.transceiver.photon_send:
            basis.append(b[0])
            loss.append(1)
        self.transmitter.load_quantum_metadata(basis, loss)

    def perform_sift(self, qf_id):
        """
        Perform sifting operation using:
        - Alice's own bases (from quantum sending)
        - Bob's bases (from classical receiver)
        - Bob's loss mask
        Generate:
        - sifted bits
        - sift mask
        """
        alice_bases = [b for b, _ in self.transceiver.photon_send]
        bob_bases = self.receiver.bases[qf_id]
        loss_mask = self.receiver.loss[qf_id]

        sifted_bits = []
        sift_mask = []

        for i, (a_basis, b_basis, loss) in enumerate(zip(alice_bases, bob_bases, loss_mask)):
            if loss == 0:
                sift_mask.append(0)
                continue
            if a_basis == b_basis:
                sifted_bits.append(self.transceiver.photon_send[i][1])  # Alice knows her original bit
                sift_mask.append(1)
            else:
                sift_mask.append(0)

        # save results
        self.sifted_bits[qf_id] = sifted_bits
        self.sift_mask[qf_id] = sift_mask

        print(f"[Alice] SIFT finished: The {qf_id} frame has {len(sifted_bits)} bits kept")

    """_________________________QBER_STAGE_________________________"""

    def generate_sample_mask(self, qf_id, sifted_bits, ones=512):
        """
        Generate sample mask and immediately extract sample bits.
        - qf_id: quantum frame id
        - sifted_bits: Alice's sifted bits for this frame
        - ones: number of sampled positions (default 512)
        """
        length = len(sifted_bits)
        if ones > length:
            raise ValueError("Sample size cannot exceed sifted key length")

        # Step 1. Generate mask (exactly `ones` positions set to 1)
        arr = [1] * ones + [0] * (length - ones)
        random.shuffle(arr)

        # Step 2. Extract sample bits according to mask
        samples = [bit for bit, flag in zip(sifted_bits, arr) if flag == 1]

        # Step 3. Save into Alice’s state
        self.sample_mask[qf_id] = arr
        self.transmitter.load_sampling_mask(arr)  # transmitter gets mask
        self.sample_bits[qf_id] = samples  # store Alice’s sample bits
        self.transmitter.load_sampling_bits(samples)  # transmitter gets sample bits

        return arr, samples

    def perform_qber(self, qf_id, peer_sample_bits):
        """
        Perform QBER estimation for a given quantum frame.

        Args:
            qf_id (int): Quantum frame ID
            peer_sample_bits (List[int]): The sample bits received from the peer (other party).

        Process:
            - Use self.sample_mask[qf_id] to extract own sample bits
            - Compare with peer's sample bits
            - Count errors and compute QBER
            - Make keep/drop decision
        Returns:
            dict: {
                "qf_id": qf_id,
                "sample_count": N,
                "error_count": E,
                "qber": E/N,
                "decision": "KEEP"/"DROP"
            }
        """
        if qf_id not in self.sifted_bits or qf_id not in self.sample_mask:
            raise ValueError(f"[{self.transceiver.name}] Missing sifted bits or sample mask for frame {qf_id}")

        # Extract own sample bits using mask
        own_sample_bits = self.sample_bits[qf_id]

        if len(own_sample_bits) != len(peer_sample_bits):
            raise ValueError(
                f"[{self.transceiver.name}] "
                f"Sample size mismatch for QBER (own={len(own_sample_bits)}, peer={len(peer_sample_bits)})")

        # Compare
        errors = sum(1 for a, b in zip(own_sample_bits, peer_sample_bits) if a != b)
        total = len(own_sample_bits)
        qber = errors / total if total > 0 else 0.0

        # Decision (e.g., threshold = 11%)
        decision = "KEEP" if qber < 0.11 else "DROP"

        # Save
        self.qber[qf_id] = {
            "sample_count": total,
            "error_count": errors,
            "qber": qber,
            "decision": decision
        }
        if self.qber[qf_id]["decision"] == "KEEP" and qf_id not in self.keep:
            self.keep.append(qf_id)
            self.errors.append(self.qber[qf_id]["error_count"])

        self.before_crc_bits[qf_id] = [bit for bit, flag in zip(self.sifted_bits[qf_id], self.sample_mask[qf_id]) if
                                       flag == 0]

        print(f"[Alice] Frame {qf_id} final sifted length: {len(self.before_crc_bits[qf_id])}")

        print(
            f"[{self.transceiver.name}] QBER Frame {qf_id}: "
            f"errors={errors}/{total}, qber={qber:.2%}, decision={decision}")

