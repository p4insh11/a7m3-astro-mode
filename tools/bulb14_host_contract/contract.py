"""In-memory signature and transaction contract for the A7M3 4.03 fixture."""

from enum import Enum, auto
from struct import pack, unpack
from threading import Lock

BASE = 0x635C6000
HOOK = 0x6391C0C6
CHECK_FN = 0x638E38D5
RESUME = 0x6391C0D3
G_SLOT = 0x647582AC
G2_SLOT = 0x64755058
R4 = 0x6391C292
ORIG12 = bytes.fromhex("d4 f8 f4 04 c7 f7 03 fc d4 f8 f4 54")
STOCK = bytes.fromhex(
    "2ad090f8783013f0400f29d024e004f5c643d3f890301bbbd4f8f4344e2b"
    "0ad004dc0b2b05d0352b1ad106e04f2b17d105e0372304e0502302e03823"
    "00e05123c4f8f434d4f8f404c7f7fbfa0123c4f8ac39c4f86c0770bd94f8"
    "f637002bd6d0"
)
R4_EDITS = {90: 0x31B8, 88: 0xF8D4, 94: 0xD0DB, 22: 0xB9FB, 12: 0xBF00, 0: 0xD005}
R4_RESTORE = tuple(reversed(tuple(R4_EDITS)))
patched = bytearray(STOCK)
for offset, halfword in R4_EDITS.items():
    patched[offset:offset + 2] = pack("<H", halfword)
PATCH = bytes(patched)


def build_trampoline(entry):
    """Encode upstream's MOVW/MOVT/BX layout for a synthetic ARM entry."""
    if not 0 < entry <= 0xFFFFFFFF or entry & 3:
        raise ValueError("expected a word-aligned 32-bit ARM entry")
    halfwords = []
    for opcode, immediate in ((0xF240, entry & 0xFFFF), (0xF2C0, entry >> 16)):
        imm4 = immediate >> 12
        i = (immediate >> 11) & 1
        imm3 = (immediate >> 8) & 7
        halfwords.extend((opcode | (i << 10) | imm4,
                          (imm3 << 12) | (12 << 8) | (immediate & 0xFF)))
    return pack("<6H", *halfwords, 0x4760, 0xBF00)


def decode_thumb_bl(instruction, address):
    first, second = unpack("<HH", instruction)
    if first & 0xF800 != 0xF000 or second & 0xD000 != 0xD000:
        raise ValueError("expected Thumb BL immediate")
    sign = (first >> 10) & 1
    i1 = 1 ^ (((second >> 13) & 1) ^ sign)
    i2 = 1 ^ (((second >> 11) & 1) ^ sign)
    offset = (sign << 24) | (i1 << 23) | (i2 << 22)
    offset |= ((first & 0x3FF) << 12) | ((second & 0x7FF) << 1)
    return address + 4 + offset - (sign << 25)


def validate_image(image):
    """Check the static replay contract and the original image's slot values."""
    for address, expected in ((HOOK, ORIG12), (R4, STOCK),
                              (RESUME & ~1, bytes.fromhex("c4 f8 6c 07")),
                              (G_SLOT, pack("<I", 0x6433CC70)),
                              (G2_SLOT, pack("<I", 0x6433A2EC))):
        start = address - BASE
        if image[start:start + len(expected)] != expected:
            raise ValueError("image mismatch at %#x" % address)
    if decode_thumb_bl(ORIG12[4:8], HOOK + 4) != CHECK_FN & ~1:
        raise ValueError("check target mismatch")
    if decode_thumb_bl(STOCK[72:76], R4 + 72) != CHECK_FN & ~1:
        raise ValueError("R4 check target mismatch")


class State(Enum):
    OFF = auto()
    OLD_R4 = auto()
    ON = auto()
    UNKNOWN = auto()


class Result(Enum):
    APPLIED = auto()
    ALREADY = auto()
    REJECTED = auto()
    BUSY = auto()
    ROLLED_BACK = auto()
    UNCONFIRMED = auto()


class Buffer:
    """Bounded fixture. Subclasses can inject read and write faults."""

    def __init__(self, hook=ORIG12, tail=STOCK):
        if len(hook) != 12 or len(tail) != 96:
            raise ValueError("incorrect fixture size")
        self._blocks = {HOOK: bytearray(hook), R4: bytearray(tail)}
        self.lock = Lock()

    def read(self, address):
        return bytes(self._blocks[address])

    def write(self, address, offset, data):
        block = self._blocks[address]
        if not 0 <= offset <= len(block) - len(data):
            raise ValueError("write outside fixture")
        block[offset:offset + len(data)] = data


class Transaction:
    def __init__(self, buffer, entry):
        self.buffer = buffer
        self.trampoline = build_trampoline(entry)

    def _snapshot(self):
        return self.buffer.read(HOOK), self.buffer.read(R4)

    def classify(self, snapshot):
        states = {
            (ORIG12, STOCK): State.OFF,
            (ORIG12, PATCH): State.OLD_R4,
            (self.trampoline, STOCK): State.ON,
        }
        return states.get(snapshot, State.UNKNOWN)

    def request(self, enable):
        if not self.buffer.lock.acquire(blocking=False):
            return Result.BUSY, None
        try:
            return self._request_locked(enable)
        finally:
            self.buffer.lock.release()

    def _request_locked(self, enable):
        try:
            initial = self._snapshot()
        except OSError:
            return Result.UNCONFIRMED, State.UNKNOWN
        before = self.classify(initial)
        target = State.ON if enable else State.OFF
        if before is State.UNKNOWN:
            return Result.REJECTED, before
        if before is target:
            return Result.ALREADY, before

        expected = (self.trampoline if enable else ORIG12, STOCK)
        writes = []
        if before is State.OLD_R4:
            writes.extend((R4, offset, STOCK[offset:offset + 2], PATCH[offset:offset + 2])
                          for offset in R4_RESTORE)
        if initial[0] != expected[0]:
            writes.append((HOOK, 0, expected[0], initial[0]))

        undo = []
        try:
            for address, offset, new, old in writes:
                # A write may modify bytes before reporting failure.
                undo.append((address, offset, old))
                self.buffer.write(address, offset, new)
                if self.buffer.read(address)[offset:offset + len(new)] != new:
                    raise OSError("write readback mismatch")
            if self._snapshot() == expected:
                return Result.APPLIED, target
        except OSError:
            pass

        for address, offset, old in reversed(undo):
            try:
                self.buffer.write(address, offset, old)
            except OSError:
                pass
        try:
            if self._snapshot() == initial:
                return Result.ROLLED_BACK, before
        except OSError:
            pass
        return Result.UNCONFIRMED, State.UNKNOWN
