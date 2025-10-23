from quantum.quantumtransceiver import Transceiver
from classical.classicaltransmitter import ClassicalTransmitter
from classical.classicalreceiver import ClassicalReceiver
import numpy as np


class Bob:
    def __init__(self):
        self.transceiver = Transceiver("bob")
        self.receiver = ClassicalReceiver("bob")
        self.transmitter = ClassicalTransmitter("bob")

        self.sifted_bits = {}
        self.sift_mask = {}
        self.sample_mask = {}
        self.sample_bits = {}
        self.qber = {}
        self.keep = []
        self.before_crc_bits = {}

    def quantum_stage(self, qf_id, photons, loss_mask):
        """
        Quantum reception stage: Bob measures incoming photons.
        - photons: list of (basis, bit) from channel (after Eve + errors)
        - loss_mask: list of 0/1 (0=lost, 1=arrived)
        """
        self.transceiver.quantum_receive(qf_id, photons, loss_mask)

    """_________________________SIFT_STAGE_________________________"""

    def bases(self, qf_id):
        """
        Prepare Bob's basis and loss for transmission.
        (loss is directly from his quantum receiver)
        """
        bases = self.transceiver.photon_recv[qf_id][0]  # Bob's measurement bases
        loss = self.transceiver.photon_recv[qf_id][2]  # Bob's loss mask
        self.transmitter.load_quantum_metadata(bases, loss)

    def perform_sift(self, qf_id):
        """
        Perform sifting operation using:
        - Alice's bases (from classical receiver)
        - Bob's own bases and results (from quantum receive)
        - Bob's loss mask
        Generate:
        - sifted bits
        - sift mask
        """
        alice_bases = self.receiver.bases[qf_id]
        bob_bases = self.transceiver.photon_recv[qf_id][0]
        bob_results = self.transceiver.photon_recv[qf_id][1]
        loss_mask = self.transceiver.photon_recv[qf_id][2]

        sifted_bits = []
        sift_mask = []

        for i, (a_basis, b_basis, loss, b_bit) in enumerate(zip(alice_bases, bob_bases, loss_mask, bob_results)):
            if loss == 0 or b_bit is None:
                sift_mask.append(0)
                continue
            if a_basis == b_basis:
                sifted_bits.append(b_bit)  # Bob keeps his measured bit
                sift_mask.append(1)
            else:
                sift_mask.append(0)

        # save results
        self.sifted_bits[qf_id] = sifted_bits
        self.sift_mask[qf_id] = sift_mask

        print(f"[Bob] SIFT finished: The {qf_id} frame has {len(sifted_bits)} bits kept")

    """_________________________QBER_STAGE_________________________"""

    def apply_sample_mask(self, qf_id, sample_mask):
        """
        Apply a SAMPLE mask (received from Alice) to Bob's sifted bits.
        - qf_id: quantum frame id
        - sample_mask: list[int], the SAMPLE mask sent by Alice
        """
        if qf_id not in self.sifted_bits:
            raise ValueError(f"[{self.transceiver.name}] Missing sifted bits for frame {qf_id}")

        sifted_bits = self.sifted_bits[qf_id]
        if len(sample_mask) != len(sifted_bits):
            raise ValueError(
                f"[{self.transceiver.name}] Sample mask length mismatch "
                f"(mask={len(sample_mask)}, sifted={len(sifted_bits)})"
            )

        # Extract Bob's sample bits
        samples = [bit for bit, flag in zip(sifted_bits, sample_mask) if flag == 1]

        # Save state
        self.sample_mask[qf_id] = sample_mask
        self.sample_bits[qf_id] = samples
        self.transmitter.load_sampling_bits(samples)

        print(f"[{self.transceiver.name}] Applied sample mask: extracted {len(samples)} sample bits")

    def perform_qber(self, qf_id, peer_sample_bits):
        """
        Perform QBER estimation (Bob side).
        - qf_id: quantum frame ID
        - peer_sample_bits: Alice's sample bits (received over classical channel)
        """
        if qf_id not in self.sample_bits:
            raise ValueError(f"[{self.transceiver.name}] Missing sample bits for frame {qf_id}")

        own_sample_bits = self.sample_bits[qf_id]

        if len(own_sample_bits) != len(peer_sample_bits):
            raise ValueError(
                f"[{self.transceiver.name}] Sample size mismatch "
                f"(own={len(own_sample_bits)}, peer={len(peer_sample_bits)})"
            )

        # Compare
        errors = sum(1 for a, b in zip(own_sample_bits, peer_sample_bits) if a != b)
        total = len(own_sample_bits)
        qber = errors / total if total > 0 else 0.0

        # Decision
        decision = "KEEP" if qber < 0.11 else "DROP"

        # Save results
        self.qber[qf_id] = {
            "sample_count": total,
            "error_count": errors,
            "qber": qber,
            "decision": decision
        }
        if self.qber[qf_id]["decision"] == "KEEP" and qf_id not in self.keep:
            self.keep.append(qf_id)

        self.before_crc_bits[qf_id] = [bit for bit, flag in zip(self.sifted_bits[qf_id], self.sample_mask[qf_id]) if
                                       flag == 0]

        print(f"[Bob] Frame {qf_id} final sifted length: {len(self.before_crc_bits[qf_id])}")

        print(
            f"[{self.transceiver.name}] QBER Frame {qf_id}: "
            f"errors={errors}/{total}, qber={qber:.2%}, decision={decision}")

