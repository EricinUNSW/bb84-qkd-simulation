import random


class Transceiver:
    def __init__(self, name, frame_length=8192):
        # Quantum data storage
        self.name = name
        self.photon_send = []
        self.photon_recv = {}
        self.frame_length = frame_length

    def reset_send(self):
        """Reset all stored states for a new run"""
        # Quantum data storage
        self.photon_send = []

    def reset_recv(self):
        self.photon_recv = {}

    """____________________Quantum_Function____________________"""

    def photon_frame_generator(self):
        """Generate one frame of photons with random basis and bit"""
        self.photon_send = [
            (random.choice([0, 1]), random.choice([0, 1]))
            for _ in range(self.frame_length)
        ]

    def quantum_send(self):
        """Send photon frame to the quantum channel"""
        return self.photon_send[:]

    def quantum_receive(self, qf_id, received_photon, loss_mask):
        """
        Receive photons from the quantum channel.
        - Each position has a random measurement basis.
        - If photon is lost (loss_mask=0), mark as None.
        - If photon received, measure with chosen basis.
        """
        bases = []
        photon_results = []

        for ph, m in zip(received_photon, loss_mask):
            my_basis = random.choice([0, 1])
            bases.append(my_basis)

            if m == 0 or ph is None:  # photon lost
                photon_results.append(None)
            else:
                true_basis, true_bit = ph
                if my_basis == true_basis:
                    photon_results.append(true_bit)
                else:
                    photon_results.append(random.choice([0, 1]))

        self.photon_recv[qf_id] = (bases, photon_results, loss_mask[:])
        return bases, photon_results, loss_mask
