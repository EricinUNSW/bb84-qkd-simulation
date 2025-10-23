import matplotlib
import matplotlib.pyplot as plt

from entity.alice import Alice
from entity.bob import Bob
from quantum.eavesdropper import Eavesdropper
from quantum.quantumchannel import Quantumchannel
from classical.classicalchannel import ClassicalChannel
from postprocessing.ldpcsupport import LDPCReconciler
from postprocessing.privacyamplifier import PrivacyAmplifier
matplotlib.use('TkAgg')


def quantum_test(qf_id: int, inter: float, alice: Alice, bob: Bob):
    """Run quantum transmission test (Alice → Channel → Eve → Bob)."""
    qc = Quantumchannel(0.05, 0.01, 0.01)
    eve = Eavesdropper(inter)

    qc.reset()
    eve.reset()

    # Alice generates photons
    alice.transceiver.photon_frame_generator()
    qc.photon_get(alice.transceiver.quantum_send())
    qc.error_pre()

    # Eve intercepts
    eve.intercept_frame(qf_id, qc.eve_get())
    eve_frame = eve.get_output_frame()
    qc.eve_back(eve_frame)

    # Bob receives
    qc.error_post()
    out, loss = qc.photon_output()
    bob.transceiver.quantum_receive(qf_id, out, loss)


def sift_test(qf_id: int, alice: Alice, bob: Bob):
    """Run sift protocol using classical channel."""
    cc = ClassicalChannel()

    # Generate bases / loss
    alice.bases()
    bob.bases(qf_id)

    total_segments = 64
    for seg in range(total_segments):
        cc.get(bob.transmitter.make_basis_frame(qf_id, seg))
        alice.receiver.receive_basis_frame(cc.give())

        cc.get(bob.transmitter.make_loss_frame(qf_id, seg))
        alice.receiver.receive_loss_frame(cc.give())

        cc.get(alice.transmitter.make_basis_frame(qf_id, seg))
        bob.receiver.receive_basis_frame(cc.give())

        cc.get(alice.transmitter.make_loss_frame(qf_id, seg))
        bob.receiver.receive_loss_frame(cc.give())

    # Perform sift
    alice.perform_sift(qf_id)
    bob.perform_sift(qf_id)


def qber_test(qf_id: int, alice: Alice, bob: Bob):
    """Run QBER estimation test between Alice and Bob."""
    cc = ClassicalChannel()

    # Step 1. Alice generates sample mask and extracts sample bits
    mask, alice_samples = alice.generate_sample_mask(qf_id, alice.sifted_bits[qf_id], ones=512)

    # Alice → Bob : send sample mask
    cc.get(alice.transmitter.make_sample_frame(qf_id, 0))
    bob.receiver.receive_sample_frame(cc.give())

    # Bob applies sample mask to extract his sample bits
    bob.apply_sample_mask(qf_id, mask)

    # Alice → Bob : send Alice's sample bits (4 segments of 128 bits)
    for seg in range(4):
        cc.get(alice.transmitter.make_compare_frame(qf_id, seg + 1))
        bob.receiver.receive_compare_frame(cc.give())

    # Bob now has Alice's sample bits
    peer_bits_for_bob = bob.receiver.sample_bits[-1]

    # Step 2. Both compute QBER
    bob.perform_qber(qf_id, peer_bits_for_bob)
    alice.perform_qber(qf_id, bob.sample_bits[qf_id])

    return bob.qber[qf_id]["qber"]


def get_error_rates(qf_id: int, alice: Alice, bob: Bob) -> tuple[float, float]:
    """Return both overall error rate and sampled error rate."""
    # Overall error rate from sifted bits
    a_bits = alice.sifted_bits[qf_id]
    b_bits = bob.sifted_bits[qf_id]

    min_len = min(len(a_bits), len(b_bits))
    errors = sum(1 for i in range(min_len) if a_bits[i] != b_bits[i])
    overall_error = errors / min_len if min_len > 0 else 0

    # Sample QBER (already computed in qber_test)
    sample_error = bob.qber[qf_id]["qber"]

    print(f"\n--- Error Rate Summary (Frame {qf_id}) ---")
    print(f"Overall error rate: {overall_error:.2%}")
    print(f"Sample QBER:        {sample_error:.2%}")

    return overall_error, sample_error


def plot_error_rates(ratios, overall_rates, sample_rates):
    """Plot error rates (overall vs sample) vs interception ratio."""
    plt.figure(figsize=(8, 6))
    plt.plot(ratios, overall_rates, marker='o', linestyle='-', label="Overall Error Rate")
    plt.plot(ratios, sample_rates, marker='s', linestyle='--', label="Sample QBER")
    plt.xlabel("Interception ratio (η)")
    plt.ylabel("Error rate (ε)")
    plt.title("Error Rates vs Interception Ratio in BB84")
    plt.grid(True)
    plt.legend()
    plt.show()


# if __name__ == "__main__":
#     alice = Alice()
#     bob = Bob()
#
#     ratios = [i / 10 for i in range(11)]
#     overall_rates = []
#     sample_rates = []
#
#     for r in ratios:
#         print(f"\n=== Interception ratio: {r:.1f} ===")
#         qf_id = 0
#         quantum_test(qf_id, r, alice, bob)
#         sift_test(qf_id, alice, bob)
#         sample_err = qber_test(qf_id, alice, bob)
#         overall_err, _ = get_error_rates(qf_id, alice, bob)
#         overall_rates.append(overall_err)
#         sample_rates.append(sample_err)
#
#     plot_error_rates(ratios, overall_rates, sample_rates)

if __name__ == "__main__":
    alice = Alice()
    bob = Bob()

    for q in range(16):
        print(f"\n=== Frame {q} ===")
        quantum_test(q, 0.2, alice, bob)
        sift_test(q, alice, bob)
        qber_test(q, alice, bob)

    print("\n=== Storage Summary ===")
    print(f"Alice sifted_bits frames: {len(alice.sifted_bits)}")
    print(f"Alice QBER records:      {len(alice.qber)}")
    print(f"Bob   sifted_bits frames: {len(bob.sifted_bits)}")
    print(f"Bob   QBER records:      {len(bob.qber)}")
    qber_dict = {fid: rec["qber"] for fid, rec in alice.qber.items()}

    ldpc = LDPCReconciler()
    result = ldpc.reconcile(alice.before_crc_bits, bob.before_crc_bits, qber_dict)

    print("\n=== LDPC Summary ===")
    print(f"Bits total : {result['total_bits']}")
    print(f"Errors     : {result['errors']}")
    print(f"BER        : {result['ber']:.3%}")
    print(f"Avg QBER   : {result['qber_est']:.2%}")
    print(f"SNR used   : {result['snr']:.2f}")
    print(f"Success    : {result['success']}")

    pa = PrivacyAmplifier(compression_ratio=0.4)
    final_key = pa.amplify(result["decoded_bits"])
    print(f"Final secure key length: {len(final_key)} bits")

