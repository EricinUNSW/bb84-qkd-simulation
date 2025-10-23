from typing import List


class ClassicalChannel:
    def __init__(self, name="channel"):
        self.name = name
        self.buffer: List[List[int]] = []   # store frames (each frame is a 144-bit list[int])
        self.log: List[List[int]] = []      # communication log (list of list[int])
        self.read_ptr = 0                   # read pointer

    def get(self, frame_bits: List[int]):
        """Transceiver sends a frame into the channel (must be a 144-bit list[int])"""
        if len(frame_bits) != 144:
            raise ValueError("Frame must be 144 bits")
        self.buffer.append(frame_bits[:])   # store a copy to prevent external modification
        self.log.append(frame_bits[:])

    def give(self) -> List[int] | None:
        """Receiver fetches the next frame from the channel (returns list[int])"""
        if self.read_ptr >= len(self.buffer):
            return None
        frame = self.buffer[self.read_ptr]
        self.read_ptr += 1
        return frame[:]   # return a copy for safety

    def dump_log(self) -> List[List[int]]:
        """Return the entire communication log (list of list[int])"""
        return [frame[:] for frame in self.log]

    def reset(self):
        """Clear the channel"""
        self.buffer.clear()
        self.log.clear()
        self.read_ptr = 0
