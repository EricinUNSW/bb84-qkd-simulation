import random


class Eavesdropper:
    def __init__(self, intercept_rate, strategy="random", frame_length=8192):
        self.intercept_rate = intercept_rate
        self.strategy = strategy
        self.frame_length = frame_length
        self.intercept_mask = []
        self.measurements = []
        self.frame_out = []
        self.intercept_log = {}
        self.measurements_log = {}
        self.frames_log = {}

    def reset(self):
        """Reset all eavesdropper states"""
        self.intercept_mask = []
        self.measurements = []
        self.frame_out = []

    """_________________QUANTUM_PART___________________"""

    def intercept_frame(self, qf_id, photon_frame):
        """
        Intercept photons with given probability.
        Choose basis depending on strategy.
        """
        self.intercept_mask = []
        self.measurements = []
        self.frame_out = []

        for basis, bit in photon_frame:
            if random.random() < self.intercept_rate:
                # basis choice strategy
                if self.strategy == "random":
                    my_basis = random.choice([0, 1])
                elif self.strategy == "fixed0":
                    my_basis = 0
                elif self.strategy == "fixed1":
                    my_basis = 1
                else:
                    my_basis = random.choice([0, 1])

                # measure photon
                if my_basis == basis:
                    measured_bit = bit
                else:
                    measured_bit = random.choice([0, 1])

                self.intercept_mask.append(1)
                self.measurements.append((my_basis, measured_bit))
                self.frame_out.append((my_basis, measured_bit))
            else:
                self.intercept_mask.append(0)
                self.measurements.append(None)
                self.frame_out.append((basis, bit))

        self.intercept_log[qf_id] = self.get_intercept_log()
        self.measurements_log[qf_id] = self.get_measurements()
        self.frames_log[qf_id] = self.get_output_frame()

    def get_intercept_log(self):
        """Return intercept mask log"""
        return self.intercept_mask[:]

    def get_measurements(self):
        """Return intercepted measurement results"""
        return self.measurements[:]

    def get_output_frame(self):
        """Return photon frame after interception"""
        return self.frame_out[:]

    
