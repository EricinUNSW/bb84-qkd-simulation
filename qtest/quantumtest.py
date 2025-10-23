from quantum.quantumtransceiver import Transceiver
from quantum.quantumchannel import Quantumchannel
from quantum.eavesdropper import Eavesdropper


def quantum_stage_test(alice, bob, qc, eve):
    """Run the quantum transmission stage (Alice->Bob with Eve interception)."""
    # Reset system state
    alice.reset_send()
    alice.reset_recv()
    bob.reset_send()
    bob.reset_recv()
    qc.reset()
    eve.reset()

    # Alice generates photons
    alice.photon_frame_generator()
    qc.photon_get(alice.quantum_send())
    qc.error_pre()

    # Eve intercepts
    eve.intercept_frame(qc.eve_get())
    eve_frame = eve.get_output_frame()
    qc.eve_back(eve_frame)

    # Bob receives
    qc.error_post()
    out, loss = qc.photon_output()
    bob.quantum_receive(0, out, loss)

    # Print results
    print("\n--- Quantum Results ---")
    print("Alice sent:", alice.photon_send[:10])
    print("Loss mask :", loss[:10])
    print("Eve meas. :", eve.get_measurements()[:10])
    print("Bob Bases :", bob.photon_recv[0][0][:10])
    print("Bob recv. :", bob.photon_recv[0][1][:10])

    total = len(alice.photon_send)
    lost = loss.count(0)
    eve_count = eve.get_intercept_log().count(1)
    received = total - lost

    print(f"\n--- Quantum Statistics ---")
    print(f"Total photons     : {total}")
    print(f"Lost photons      : {lost} ({lost / total:.2%})")
    print(f"Eve intercepted   : {eve_count} ({eve_count / total:.2%})")
    print(f"Bob actually got  : {received}")


if __name__ == "__main__":
    # Initialize system components
    a = Transceiver("Alice")
    b = Transceiver("Bob")
    q = Quantumchannel(loss_rate=0.1)
    e = Eavesdropper(intercept_rate=0.3)

    # Run tests
    quantum_stage_test(a, b, q, e)
