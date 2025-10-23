from classicalsupport import Frame
from classical.classicalchannel import ClassicalChannel


def run_tests():
    print("===== TESTING BB84 CLASSICAL FRAMES =====")

    # ---------- BASIS Frame ----------
    bases = [0, 1] * 64
    frame = Frame.make_basis_frame(1, 0, bases)
    parsed = Frame.parse_basis_frame(frame)
    print("\n[BASIS FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- LOSS Frame ----------
    loss_mask = [1] * 128
    frame = Frame.make_loss_frame(2, 0, loss_mask)
    parsed = Frame.parse_loss_frame(frame)
    print("\n[LOSS FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- SIFT Frame ----------
    sift_mask = [0, 1] * 64
    frame = Frame.make_sift_frame(3, 0, sift_mask)
    parsed = Frame.parse_sift_frame(frame)
    print("\n[SIFT FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- SAMPLE Frame ----------
    sample_mask = [1 if i % 3 == 0 else 0 for i in range(128)]
    frame = Frame.make_sample_frame(4, 0, sample_mask)
    parsed = Frame.parse_sample_frame(frame)
    print("\n[SAMPLE FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- QBER Frame ----------
    frame = Frame.make_qber_frame(5, error_count=13, sample_count=512)
    parsed = Frame.parse_qber_frame(frame)
    print("\n[QBER FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- DECISION Frame ----------
    frame = Frame.make_decision_frame(6, keep=True)
    parsed = Frame.parse_decision_frame(frame)
    print("\n[DECISION FRAME - KEEP]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    frame = Frame.make_decision_frame(6, keep=False)
    parsed = Frame.parse_decision_frame(frame)
    print("\n[DECISION FRAME - DROP]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- SAMPLE COMPARE Frame (SCF) ----------
    bits = [1 if i % 2 == 0 else 0 for i in range(128)]
    frame = Frame.make_scf_frame(7, 1, bits)
    parsed = Frame.parse_scf_frame(frame)
    print("\n[COMPARE FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- LDPC MATRIX Frame ----------
    # 构造一个示例 7x17 矩阵
    matrix = [
        [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
        [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        [1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1],
        [0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0],
        [1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1],
        [0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0],
        [1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1],
    ]

    frame = Frame.make_ldpc_matrix_frame(8, 0, matrix)
    parsed = Frame.parse_ldpc_matrix_frame(frame)
    print("\n[LDPC MATRIX FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- LDPC SYNDROME Frame ----------
    syndromes = [
        [1, 0, 0, 0, 0, 0, 0],  # group 1
        [0, 1, 0, 0, 0, 0, 0],  # group 2
        [0, 0, 1, 0, 0, 0, 0],  # group 3
        [1, 0, 0, 0, 0, 0, 0],  # group 4
        [0, 1, 0, 0, 0, 0, 0],  # group 5
        [0, 0, 1, 0, 0, 0, 0],  # group 6
        [1, 0, 0, 0, 0, 0, 0],  # group 7
        [0, 1, 0, 0, 0, 0, 0],  # group 8
        [0, 0, 1, 0, 0, 0, 0],  # group 9
        [1, 0, 0, 0, 0, 0, 0],  # group 10
    ]
    frame = Frame.make_ldpc_syndrome_frame(9, 0, syndromes)
    parsed = Frame.parse_ldpc_syndrome_frame(frame)
    print("\n[LDPC SYNDROME FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- PRIVACY AMPLIFICATION Frame ----------
    matrix = [[(i + j) % 2 for j in range(17)] for i in range(8)]
    frame = Frame.make_privacy_frame(10, matrix)
    parsed = Frame.parse_privacy_frame(frame)
    print("\n[PRIVACY AMPLIFICATION FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    # ---------- FINAL Frame ----------
    frame = Frame.make_final_frame(11)
    parsed = Frame.parse_final_frame(frame)
    print("\n[FINAL FRAME]")
    print("Frame Bits :", Frame.bits_to_bitstring(frame))
    print("Parsed Info:", parsed)

    print("\n===== ALL TESTS COMPLETED =====")


def run_channel_test():
    print("===== TESTING CLASSICAL CHANNEL =====")

    channel = ClassicalChannel("test-channel")

    # 生成帧（list[int]）
    basis = Frame.make_basis_frame(1, 0, [0, 1] * 64)  # 128 位
    loss = Frame.make_loss_frame(2, 0, [1] * 128)  # 128 位
    qber = Frame.make_qber_frame(3, 5, 256)  # err=5, sample=256
    decision = Frame.make_decision_frame(4, keep=True)  # keep=1

    frames = [basis, loss, qber, decision]

    # Alice → channel
    for f in frames:
        channel.get(f)

    # Bob ← channel
    idx = 0
    while True:
        frame_bits = channel.give()
        if frame_bits is None:
            break
        print(f"\n[Frame {idx}]")
        print("Frame Bits :", frame_bits)  # 直接打印 list[int]

        parsed = Frame.parse_frame(frame_bits)  # 解码
        print("Parsed Info:", parsed)
        idx += 1

    # 打印通信日志
    print("\n===== COMMUNICATION LOG =====")
    for i, log_frame in enumerate(channel.dump_log()):
        print(f"Log[{i}] : {log_frame}")

    print("===== CHANNEL TEST COMPLETE =====")


if __name__ == "__main__":
    run_tests()
    run_channel_test()
