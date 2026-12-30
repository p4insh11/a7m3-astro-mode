"""In-memory A7CF reference. Card events and each I/O boundary are synthetic."""

from dataclasses import dataclass
from enum import Enum, auto
from struct import Struct
from typing import Dict, Optional, Tuple
from zlib import crc32


@dataclass(frozen=True)
class Preferences:
    astro_mode: int = 0
    bulb_test: int = 0


DEFAULT = Preferences()
VERSION = 2
_PREFIX = Struct('<4sII')
_HEADER = Struct('<4s4I')
SIZE = 28
_LEGACY_SIZE = 36
FORMAL_PATH = 'A7M3AST/ASTRO.CFG'
TEMPORARY_PATH = 'A7M3AST/ASTRO.TMP'
_U32 = Struct('<I')


class UnsupportedVersion(ValueError):
    pass


def encode(p: Preferences) -> bytes:
    values = (p.astro_mode, p.bulb_test)
    if any(type(value) is not int or value not in (0, 1) for value in values):
        raise ValueError('preference out of range')
    body = _HEADER.pack(b'A7CF', VERSION, SIZE, *values)
    return body + _U32.pack(crc32(body)) + b'END!'


def decode(data: bytes) -> Preferences:
    # One extra byte beyond the largest recognized envelope detects overflow.
    if len(data) not in (SIZE, _LEGACY_SIZE):
        raise ValueError('wrong record size or EOF')
    magic, version, size = _PREFIX.unpack_from(data)
    if magic != b'A7CF':
        raise ValueError('wrong magic')
    if size != len(data):
        raise ValueError('wrong length field')
    if version == 1 and size == _LEGACY_SIZE:
        raise UnsupportedVersion(version)
    if size != SIZE:
        raise ValueError('wrong record size')
    if version != VERSION:
        raise UnsupportedVersion(version)
    checksum_offset = _HEADER.size
    if data[-4:] != b'END!':
        raise ValueError('wrong end marker')
    if _U32.unpack_from(data, checksum_offset)[0] != crc32(data[:checksum_offset]):
        raise ValueError('wrong checksum')
    _, _, _, astro_mode, bulb_test = _HEADER.unpack_from(data)
    p = Preferences(astro_mode, bulb_test)
    encode(p)  # Reuse the writer's field validation.
    return p


class ReadStatus(Enum):
    VALID = auto()
    MISSING = auto()
    DAMAGED = auto()
    UNSUPPORTED = auto()
    INCOMPLETE = auto()


@dataclass(frozen=True)
class CardKey:
    slot: int
    volume: str
    mount_generation: int


@dataclass
class Card:
    key: Optional[CardKey]
    formal: Optional[bytes] = None
    temporary: Optional[bytes] = None
    ready: bool = True
    read_error: bool = False
    writable: bool = True
    publish_supported: bool = True


def read_card(card: Optional[Card]) -> Tuple[ReadStatus, Preferences]:
    if card is None or not card.ready or card.key is None or card.read_error:
        return ReadStatus.INCOMPLETE, DEFAULT
    if card.formal is None:
        return ReadStatus.MISSING, DEFAULT
    try:
        return ReadStatus.VALID, decode(card.formal)
    except UnsupportedVersion:
        return ReadStatus.UNSUPPORTED, DEFAULT
    except ValueError:
        return ReadStatus.DAMAGED, DEFAULT


@dataclass
class FakeClock:
    # Monotonic elapsed milliseconds. The model has no fixed-width clock.
    milliseconds: int = 0

    def advance(self, milliseconds: int) -> None:
        if milliseconds < 0:
            raise ValueError('clock cannot run backward')
        self.milliseconds += milliseconds


class Activity(Enum):
    IDLE = auto()
    SHOOTING = auto()
    CARD_WRITE = auto()
    HALF_PRESS = auto()
    EXPOSURE = auto()
    TIMER = auto()
    INTERVAL = auto()
    UNKNOWN = auto()


class Phase(Enum):
    CREATE = auto()
    WRITE = auto()
    FILE_SYNC = auto()
    CLOSE = auto()
    CHECK_TEMP = auto()
    PUBLISH = auto()
    METADATA_SYNC = auto()
    CHECK_FORMAL = auto()
    ACK = auto()


_PHASES = tuple(Phase)


@dataclass(frozen=True)
class Request:
    generation: object
    number: int
    binding: CardKey
    snapshot: Preferences
    record: bytes


@dataclass
class Transaction:
    request: Request
    phase: Phase = Phase.CREATE

    @property
    def published(self) -> bool:
        return self.phase in (Phase.METADATA_SYNC, Phase.CHECK_FORMAL, Phase.ACK)


class Session:
    """One manual RAM session with one background transaction and explicit receipts.

    Each step represents one serialized operation under a synthetic idle permit.
    Tests can change the card, activity, or session between any two steps.
    """

    def __init__(self, clock: FakeClock, cards: Dict[int, Card], slot: int):
        self.clock = clock
        self.cards = cards
        self.generation = object()
        self.active = True
        self.asleep = False
        self.activity = Activity.UNKNOWN
        self.coordinated = True
        self.slot = slot
        self.binding = None
        self.frozen = False
        self.current = DEFAULT
        self.draft = None
        self.saved = None
        self.edited = False
        self.due = None
        self.conflict = False
        self.replacement_required = False
        self.failure = None
        self.commit_unknown = False
        self.uncertain_record = None
        self.transaction = None
        self.number = 0
        self.expected_formal = None
        self.read_status = ReadStatus.INCOMPLETE
        self.load()

    @property
    def current_is_saved(self) -> bool:
        return (self.active and not self.frozen and not self.commit_unknown
                and self.saved == self.current
                and self.expected_formal == encode(self.current)
                and (self.transaction is None or not self.transaction.published))

    def _bound_card(self) -> Optional[Card]:
        card = self.cards.get(self.slot)
        if (card is None or not card.ready or self.binding is None
                or card.key != self.binding):
            return None
        return card

    def _check_binding(self) -> Optional[Card]:
        if self.frozen:
            return None
        card = self._bound_card()
        if card is None and self.binding is not None:
            self.frozen = True
            self.due = None
            self._fail('binding lost')
        return card

    def load(self) -> None:
        if not self.active or self.asleep or self.read_status != ReadStatus.INCOMPLETE:
            return
        card = self.cards.get(self.slot)
        if card is not None and card.ready and card.key is not None:
            if self.binding is None and card.key.slot == self.slot:
                self.binding = card.key
        card = self._check_binding()
        self.read_status, loaded = read_card(card)
        if self.read_status == ReadStatus.INCOMPLETE:
            return
        self.expected_formal = card.formal
        self.saved = loaded if self.read_status == ReadStatus.VALID else None
        self.replacement_required = self.read_status == ReadStatus.DAMAGED
        if self.edited:
            self.conflict = True
            self.due = None
        else:
            self.current = loaded

    def resolve_conflict(self, keep_current: bool) -> None:
        if not self.active or not self.conflict:
            return
        if not keep_current:
            self.current = self.saved if self.saved is not None else DEFAULT
        else:
            self.replacement_required = True
        self.conflict = False

    def authorize_replacement(self) -> None:
        if (self.active and not self.asleep and not self.conflict
                and self.replacement_required and self._check_binding() is not None
                and self.read_status not in (ReadStatus.UNSUPPORTED, ReadStatus.INCOMPLETE)):
            self.replacement_required = False
            self.due = self.clock.milliseconds + 1500

    def select(self, slot: int) -> None:
        if not self.active or self.asleep or (
                self.transaction is not None and self.transaction.published):
            return
        self.transaction = None
        self.slot = slot
        self.binding = None
        self.frozen = False
        self.current = DEFAULT
        self.saved = None
        self.draft = None
        self.edited = False
        self.conflict = False
        self.replacement_required = False
        self.failure = None
        self.commit_unknown = False
        self.uncertain_record = None
        self.due = None
        self.expected_formal = None
        self.read_status = ReadStatus.INCOMPLETE
        self.load()

    def close_menu(self) -> None:
        self.draft = None

    def confirm(self, p: Preferences) -> None:
        if not self.active:
            return
        encode(p)
        self.close_menu()
        if p != self.current:
            self.current = p
            self.edited = True
            self.due = self.clock.milliseconds + 1500

    def sleep(self) -> None:
        self.asleep = True
        self.activity = Activity.UNKNOWN

    def wake(self) -> None:
        self.asleep = False
        self._check_binding()
        self.load()

    def exit(self) -> None:
        if self.transaction is not None and self.transaction.published:
            self._fail('exit after publication')
        self.active = False
        self.due = None
        self.transaction = None
        self.close_menu()

    def _fail(self, reason: str) -> None:
        if self.transaction is not None and self.transaction.published:
            self.commit_unknown = True
            self.uncertain_record = self.transaction.request.record
        self.failure = reason
        self.transaction = None

    def retry(self) -> bool:
        if not self.active or self.asleep or self.failure is None:
            return False
        card = self._check_binding()
        if card is None or card.read_error:
            return False
        if self.commit_unknown or card.formal != self.expected_formal:
            status, _ = read_card(card)
            if status == ReadStatus.INCOMPLETE:
                return False
            self.read_status = status
            if status == ReadStatus.DAMAGED or (
                    status == ReadStatus.VALID
                    and card.formal != self.expected_formal
                    and card.formal != self.uncertain_record):
                self.replacement_required = True
            self.expected_formal = card.formal
            self.commit_unknown = False
            self.uncertain_record = None
        self.failure = None
        self.due = self.clock.milliseconds + 1500
        return True

    def step(self, fault: Optional[str] = None) -> None:
        """Advance one phase. Fault strings describe a failure of that phase."""
        if not self.active or self.asleep:
            return
        self.load()
        card = self._check_binding()
        if (card is None or self.failure is not None or self.conflict
                or self.replacement_required
                or self.read_status not in (ReadStatus.MISSING, ReadStatus.VALID, ReadStatus.DAMAGED)):
            return
        if self.activity != Activity.IDLE or not self.coordinated or not card.publish_supported:
            return
        if self.transaction is None:
            if self.due is None or self.clock.milliseconds < self.due:
                return
            self.due = None
            if self.current == self.saved and self.expected_formal == encode(self.current):
                return
            if not card.writable:
                self._fail('read-only card')
                return
            self.number += 1
            request = Request(self.generation, self.number, self.binding,
                              self.current, encode(self.current))
            self.transaction = Transaction(request)
        self._perform(card, fault)

    def _perform(self, card: Card, fault: Optional[str]) -> None:
        transaction = self.transaction
        phase = transaction.phase
        record = transaction.request.record
        if phase == Phase.ACK:
            return
        if not card.writable:
            self._fail('read-only card')
            return
        if fault is not None:
            if phase == Phase.WRITE and fault == 'short write':
                card.temporary = record[:-1]
            self._fail(fault)
            return

        if phase == Phase.CREATE:
            card.temporary = b''
        elif phase == Phase.WRITE:
            card.temporary = record
        elif phase == Phase.CHECK_TEMP:
            if card.read_error or card.temporary != record:
                self._fail('temporary verification failed')
                return
        elif phase == Phase.PUBLISH:
            if card.read_error or card.temporary != record:
                self._fail('temporary changed before publication')
                return
            if card.formal != self.expected_formal:
                self._fail('formal file changed before publication')
                return
            card.formal = card.temporary
            card.temporary = None
        elif phase == Phase.CHECK_FORMAL:
            if card.read_error or card.formal != record:
                self._fail('formal verification failed')
                return
        transaction.phase = _PHASES[_PHASES.index(phase) + 1]

    def acknowledge(self, request: Request) -> bool:
        if not self.active or self.asleep or self._check_binding() is None:
            return False
        transaction = self.transaction
        if transaction is None or transaction.phase != Phase.ACK or request != transaction.request:
            return False
        self.saved = request.snapshot
        self.expected_formal = request.record
        self.read_status = ReadStatus.VALID
        self.transaction = None
        return True
