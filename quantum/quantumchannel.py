import random


class Quantumchannel:
    def __init__(self, loss_rate, error_rate_pre=0.0, error_rate_post=0.0, frame_length=8192):
        self.photon_out = []
        self.photon_eve_post = []
        self.photon_eve_pre = []
        self.photon_in = []
        self.error_mask_post = []
        self.error_mask_pre = []
        self.loss_mask = []

        self.loss_rate = loss_rate
        self.error_rate_pre = error_rate_pre
        self.error_rate_post = error_rate_post
        self.frame_length = frame_length

    def reset(self):
        """Reset masks and buffers for a new quantum frame"""
        self.loss_mask = [1 if random.random() > self.loss_rate else 0 for _ in range(self.frame_length)]
        self.error_mask_pre = [1 if random.random() < self.error_rate_pre else 0 for _ in range(self.frame_length)]
        self.error_mask_post = [1 if random.random() < self.error_rate_post else 0 for _ in range(self.frame_length)]

        self.photon_in = []
        self.photon_eve_pre = []
        self.photon_eve_post = []
        self.photon_out = []

    def photon_get(self, photon_alice):
        """Input photons from Alice"""
        self.photon_in = photon_alice[:]
        print("[QC] Got from Alice     :", self.photon_in[:10])

    def error_pre(self):
        """Apply pre-eavesdropping error mask"""
        self.photon_eve_pre = []
        for (basis, bit), flip in zip(self.photon_in, self.error_mask_pre):
            if flip == 1:
                bit = 1 - bit
            self.photon_eve_pre.append((basis, bit))
        print("[QC] After pre-error    :", self.photon_eve_pre[:10])

    def eve_get(self):
        """Return photon sequence after pre-error for Eve"""
        print("[QC] Sent to Eve        :", self.photon_eve_pre[:10])
        return self.photon_eve_pre[:]

    def eve_back(self, eve_back):
        """Take photons back from Eve after interception"""
        self.photon_eve_post = eve_back[:]
        print("[QC] Back from Eve      :", self.photon_eve_post[:10])

    def error_post(self):
        """Apply post-eavesdropping error mask"""
        out = []
        for (basis, bit), flip in zip(self.photon_eve_post, self.error_mask_post):
            if flip == 1:
                bit = 1 - bit
            out.append((basis, bit))
        self.photon_out = out
        print("[QC] After post-error   :", self.photon_out[:10])

    def photon_output(self):
        """Return photons and loss mask to Bob"""
        print("[QC] Output to Bob      :", self.photon_out[:10])
        return self.photon_out[:], self.loss_mask[:]
