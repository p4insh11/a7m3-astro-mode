"""Host-only model of the independent ASTRO persistence contract."""

from dataclasses import dataclass
from enum import Enum
import struct
from typing import Callable, Dict, Optional, Tuple
import zlib


MAGIC = b"ASPC"
TARGET = b"A7M3-403"
VERSION = 2
HEADER = struct.Struct(">4sB8sHQ")
CRC = struct.Struct(">I")
MAX_PAYLOAD = 32
MAX_GENERATION = (1 << 64) - 1
SLOTS = ("A", "B")


@dataclass(frozen=True)
class Preferences:
    astro_mode: bool = False
    bulb_test: bool = False

    def __post_init__(self):
        if type(self.astro_mode) is not bool or type(self.bulb_test) is not bool:
            raise ValueError("preferences must be boolean")


DEFAULT = Preferences()


@dataclass(frozen=True)
class Record:
    generation: int
    version: int
    preferences: Optional[Preferences]


def encode(preferences: Preferences, generation: int, version: int = VERSION) -> bytes:
    if not 1 <= generation <= MAX_GENERATION:
        raise ValueError("generation out of range")
    if version == 1 and preferences.bulb_test:
        raise ValueError("version 1 cannot encode bulb_test")
    payload = bytes((preferences.astro_mode, preferences.bulb_test))
    if version == 1:
        payload = payload[:1]
    data = HEADER.pack(MAGIC, version, TARGET, len(payload), generation) + payload
    return data + CRC.pack(zlib.crc32(data))


def decode(raw: bytes) -> Record:
    if not HEADER.size + CRC.size <= len(raw) <= HEADER.size + MAX_PAYLOAD + CRC.size:
        raise ValueError("record size")
    magic, version, target, size, generation = HEADER.unpack_from(raw)
    data, checksum = raw[:-CRC.size], raw[-CRC.size:]
    if (magic != MAGIC or target != TARGET or generation == 0 or version == 0
            or size != len(data) - HEADER.size
            or CRC.unpack(checksum)[0] != zlib.crc32(data)):
        raise ValueError("invalid envelope")
    if version > VERSION:
        return Record(generation, version, None)
    payload = data[HEADER.size:]
    if len(payload) != version or any(field not in (0, 1) for field in payload):
        raise ValueError("invalid fields")
    astro_mode = bool(payload[0])
    bulb_test = version == VERSION and bool(payload[1])
    return Record(generation, version, Preferences(astro_mode, bulb_test))


@dataclass(frozen=True)
class Selection:
    preferences: Preferences = DEFAULT
    generation: int = 0
    slot: Optional[str] = None
    read_only: bool = False
    reason: str = "no valid slot"
    stock_available: bool = True


def select(published: Dict[str, bytes]) -> Selection:
    records = {}
    for slot in SLOTS:
        try:
            records[slot] = decode(published[slot])
        except (KeyError, ValueError):
            continue
    if not records:
        return Selection()
    if any(record.preferences is None for record in records.values()):
        return Selection(read_only=True, reason="newer version")
    if len(records) == 2:
        a, b = records["A"], records["B"]
        if a.generation == b.generation and a.preferences != b.preferences:
            return Selection(read_only=True, reason="same generation conflict")
    slot = max(records, key=lambda name: records[name].generation)
    record = records[slot]
    return Selection(record.preferences, record.generation, slot,
                     record.generation == MAX_GENERATION,
                     "generation exhausted" if record.generation == MAX_GENERATION else "")


class Phase(Enum):
    WRITE = "write"
    SYNC = "sync"
    CLOSE = "close"
    READBACK = "readback"
    PUBLISH = "publish"
    DURABLE = "durable"
    RECEIPT = "receipt"


class StorageError(Exception):
    pass


class Deferred(StorageError):
    pass


class SimulatedStorage:
    """Published bytes survive reboot. Staging and pre-durable publication do not."""

    def __init__(self, capacity: int = 3 * (HEADER.size + 2 + CRC.size)):
        self.published: Dict[str, bytes] = {}
        self.staged = b""
        self.capacity = capacity
        self.trace = []
        self.hook: Callable[[Phase], None] = lambda phase: None
        self.enabled = True
        self.ready = True
        self.partial_write = False
        self.bad_readback = False

    def load(self) -> Selection:
        if not self.enabled or not self.ready:
            return Selection(read_only=True, reason="backend unavailable")
        return select(self.published)

    def boundary(self, phase: Phase) -> None:
        self.trace.append(phase)
        self.hook(phase)

    def commit(self, slot: str, raw: bytes, can_publish: Callable[[], bool]) -> None:
        try:
            self.boundary(Phase.WRITE)
            if len(raw) + sum(map(len, self.published.values())) > self.capacity:
                raise StorageError("quota")
            self.staged = raw[:-1] if self.partial_write else raw
            if len(self.staged) != len(raw):
                raise StorageError("partial write")
            self.boundary(Phase.SYNC)
            self.boundary(Phase.CLOSE)
            self.boundary(Phase.READBACK)
            observed = self.staged[:-1] if self.bad_readback else self.staged
            if observed != raw:
                raise StorageError("readback mismatch")
            decode(observed)
            self.boundary(Phase.PUBLISH)
            if not self.enabled or not self.ready:
                raise StorageError("backend unavailable")
            if not can_publish():
                raise Deferred("capture state changed")
            self.boundary(Phase.DURABLE)
            if not self.enabled or not self.ready:
                raise StorageError("backend unavailable")
            if not can_publish():
                raise Deferred("capture state changed")
            self.published[slot] = observed
            self.boundary(Phase.RECEIPT)
        finally:
            self.staged = b""


class FakeClock:
    def __init__(self):
        self.now = 0

    def advance(self, ticks: int) -> None:
        if ticks < 0:
            raise ValueError("clock must be monotonic")
        self.now += ticks


class Capture(Enum):
    IDLE = "idle"
    HALF_PRESS = "half press"
    EXPOSURE = "exposure"
    CARD_WRITE = "card write"
    ARMED = "timer or interval armed"
    SUSPENDING = "suspending"
    UNKNOWN = "unknown"


class Status(Enum):
    LOADED = "loaded"
    DRAFT = "draft"
    PENDING = "pending"
    WRITING = "writing"
    SAVED = "saved"
    FAILED = "failed or unconfirmed"
    READ_ONLY = "read only"


@dataclass(frozen=True)
class Receipt:
    session: int
    request: int
    generation: int


class Persistence:
    """Single writer across ticks of one host session."""

    def __init__(self, storage: SimulatedStorage, clock: FakeClock, session: int,
                 debounce: int = 3, freshness: int = 2):
        self.storage = storage
        self.clock = clock
        self.session = session
        self.debounce = debounce
        self.freshness = freshness
        self.request = 0
        self.capture: Optional[Tuple[Capture, int]] = None
        self.expected: Optional[Receipt] = None
        self.pending: Optional[Preferences] = None
        self.deadline = 0
        self.error = ""
        self.suspended = False
        self.closed = False
        self.selection = storage.load()
        self.draft = self.selection.preferences
        self.status = Status.READ_ONLY if self.selection.read_only else Status.LOADED

    def observe(self, state: Capture) -> None:
        if not self.suspended and not self.closed:
            self.capture = (state, self.clock.now)

    def fresh_idle(self) -> bool:
        if self.suspended or self.closed or self.capture is None:
            return False
        state, when = self.capture
        return state is Capture.IDLE and self.clock.now - when <= self.freshness

    def edit(self, preferences: Preferences) -> None:
        if self.suspended or self.closed or self.selection.read_only or self.expected:
            return
        self.draft = preferences
        if self.pending is None:
            self.status = Status.DRAFT

    def confirm(self) -> None:
        if (self.suspended or self.closed or self.selection.read_only
                or self.expected or self.status is Status.FAILED):
            return
        self.pending = self.draft
        self.deadline = self.clock.now + self.debounce
        self.status = Status.PENDING

    def tick(self) -> None:
        if (self.status is not Status.PENDING or self.clock.now < self.deadline
                or not self.fresh_idle()):
            return
        self.selection = self.storage.load()
        if self.selection.read_only:
            self.error = self.selection.reason
            self.status = Status.READ_ONLY
            return
        generation = self.selection.generation + 1
        slot = "B" if self.selection.slot == "A" else "A"
        self.request += 1
        receipt = Receipt(self.session, self.request, generation)
        self.expected = receipt
        self.status = Status.WRITING
        try:
            self.storage.commit(slot, encode(self.pending, generation), self.fresh_idle)
        except Deferred:
            if not self.closed:
                self.status = Status.PENDING
        except StorageError as exc:
            if not self.closed:
                self.status = Status.FAILED
                self.error = str(exc)
        else:
            if not self.accept(receipt) and not self.closed:
                self.status = Status.FAILED
                self.error = "receipt unconfirmed"
        finally:
            self.expected = None

    def accept(self, receipt: Receipt) -> bool:
        if self.closed or self.suspended or self.status is not Status.WRITING:
            return False
        if receipt != self.expected:
            return False
        selected = self.storage.load()
        if selected.generation != receipt.generation or selected.preferences != self.pending:
            return False
        self.selection = selected
        self.pending = None
        self.error = ""
        self.status = Status.SAVED if self.draft == self.selection.preferences else Status.DRAFT
        return True

    def retry(self) -> None:
        if (self.status in (Status.FAILED, Status.READ_ONLY) and self.pending is not None
                and not self.closed and not self.suspended):
            self.selection = self.storage.load()
            if not self.selection.read_only:
                self.status = Status.PENDING
                self.deadline = self.clock.now

    def suspend(self) -> None:
        self.suspended = True
        self.capture = None

    def wake(self) -> None:
        if self.closed:
            return
        self.suspended = False
        self.capture = None
        previous = self.selection
        self.selection = self.storage.load()
        if self.selection.read_only:
            self.status = Status.READ_ONLY
            self.error = self.selection.reason
            if self.pending is None:
                self.draft = self.selection.preferences
        elif self.pending is None and (self.status is not Status.DRAFT or previous != self.selection):
            self.draft = self.selection.preferences
            self.status = Status.LOADED
            self.error = ""

    def exit(self) -> None:
        self.closed = True
        self.pending = None
        self.capture = None
        self.draft = self.selection.preferences
        self.status = Status.READ_ONLY if self.selection.read_only else Status.LOADED
