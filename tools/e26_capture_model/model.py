"""Host-only classification and replay of synthetic E26 snapshots."""

from dataclasses import dataclass
from enum import Enum, IntFlag
from typing import Iterable, Mapping, Optional, Tuple


class Signal(IntFlag):
    S1 = 1 << 0
    S2 = 1 << 1
    EXPOSURE = 1 << 2
    CARD_ACTIVE = 1 << 3
    CARD_PENDING = 1 << 4
    SELF_TIMER = 1 << 5
    INTERVAL_SESSION = 1 << 6
    INTERVAL_WAIT = 1 << 7
    PLAYBACK = 1 << 8
    OWNER_UNCERTAIN = 1 << 9


class Query(IntFlag):
    CAPTURE_OK = 1 << 0
    CAPTURE_PARAM = 1 << 1
    TIMER_OK = 1 << 2
    TIMER_PARAM = 1 << 3


ALL_SIGNALS = Signal(sum(Signal))
ALL_QUERY_BITS = Query(sum(Query))


class State(str, Enum):
    IDLE = "空闲候选"
    HALF_PRESS = "半按"
    EXPOSURE = "曝光"
    CARD = "写卡"
    WAIT = "自拍或间隔等待"
    UNKNOWN = "状态不明"


STATE_SIGNALS = (
    (State.HALF_PRESS, Signal.S1),
    (State.EXPOSURE, Signal.EXPOSURE),
    (State.CARD, Signal.CARD_ACTIVE | Signal.CARD_PENDING),
    (State.WAIT, Signal.SELF_TIMER | Signal.INTERVAL_SESSION | Signal.INTERVAL_WAIT),
)


@dataclass(frozen=True)
class Sample:
    epoch: int
    generation: int
    seq: int
    ms: int
    shot: int  # Synthetic start/scheduling counter, including starts between samples.
    query: Query
    capture_raw: int
    timer_raw: int
    valid: Signal
    active: Signal


@dataclass(frozen=True)
class Result:
    states: Tuple[State, ...]
    active: Signal
    reasons: Tuple[str, ...]

    @property
    def idle(self) -> bool:
        return self.states == (State.IDLE,)


@dataclass(frozen=True)
class IdleCheck:
    stream_id: object
    revision: int
    seq: int
    shot: int


class Stream:
    """One source, epoch and object generation. Integrity errors latch."""

    def __init__(self, epoch: int, generation: int, max_age_ms: int):
        if max_age_ms < 0:
            raise ValueError("negative age limit")
        self._identity = object()
        self.epoch = epoch
        self.generation = generation
        self.max_age_ms = max_age_ms
        self.latest: Optional[Sample] = None
        self.errors: Tuple[str, ...] = ()
        self.last_non_idle_seq = 0

    def ingest(self, sample: Sample) -> None:
        previous = self.latest
        error = None
        if (sample.epoch, sample.generation) != (self.epoch, self.generation):
            error = "identity_changed"
        elif previous is not None and (
            sample.seq <= previous.seq or sample.ms < previous.ms or sample.shot < previous.shot
        ):
            error = "out_of_order"
        elif sample.seq != (previous.seq + 1 if previous is not None else 1):
            error = "sample_gap"
        elif previous is not None and sample.ms - previous.ms > self.max_age_ms:
            error = "sampling_interval_exceeded"

        if error:
            self.errors += (error,)
            return

        self.latest = sample
        if not self.classify(sample.ms).idle:
            self.last_non_idle_seq = sample.seq

    def classify(self, now_ms: int) -> Result:
        sample = self.latest
        if self.errors:
            return Result((State.UNKNOWN,), Signal(0), self.errors)
        if sample is None:
            return Result((State.UNKNOWN,), Signal(0), ("no_sample",))
        if not 0 <= now_ms - sample.ms <= self.max_age_ms:
            return Result((State.UNKNOWN,), Signal(0), ("stale_or_future",))

        valid = sample.valid
        reasons = []
        if sample.query & (Query.CAPTURE_OK | Query.CAPTURE_PARAM) != (
            Query.CAPTURE_OK | Query.CAPTURE_PARAM
        ):
            reasons.append("capture_query_invalid")
        if sample.query & (Query.TIMER_OK | Query.TIMER_PARAM) != (
            Query.TIMER_OK | Query.TIMER_PARAM
        ):
            valid &= ~Signal.SELF_TIMER
            reasons.append("timer_query_invalid")
        if valid != ALL_SIGNALS:
            reasons.append("missing_validity")
        if int(sample.active) & ~int(sample.valid):
            reasons.append("activity_without_validity")

        active = sample.active & valid
        if valid & Signal.INTERVAL_SESSION and active & Signal.INTERVAL_WAIT:
            if not active & Signal.INTERVAL_SESSION:
                reasons.append("interval_wait_without_session")
        if active & (Signal.S2 | Signal.PLAYBACK | Signal.OWNER_UNCERTAIN):
            reasons.append("capture_context_busy")

        states = tuple(state for state, flags in STATE_SIGNALS if active & flags)
        if reasons:
            states += (State.UNKNOWN,)
        return Result(states or (State.IDLE,), active, tuple(reasons))

    def remember_idle(self, revision: int, now_ms: int) -> Optional[IdleCheck]:
        sample = self.latest
        if sample is None or not self.classify(now_ms).idle:
            return None
        return IdleCheck(self._identity, revision, sample.seq, sample.shot)

    def recheck_idle(self, check: IdleCheck, revision: int, now_ms: int) -> bool:
        """Revalidate observations only, within the stream that issued the check."""
        sample = self.latest
        return (
            sample is not None
            and self.classify(now_ms).idle
            and check.stream_id is self._identity
            and check.revision == revision
            and self.last_non_idle_seq < check.seq < sample.seq
            and check.shot == sample.shot
        )


class Verdict(str, Enum):
    PASS = "通过"
    FAIL = "失败"
    UNCONFIRMED = "未确认"


@dataclass(frozen=True)
class Audit:
    verdict: Verdict
    reasons: Tuple[str, ...]


def _record(line: str, width: int) -> Tuple[int, ...]:
    fields = line[:-1].split(" ")
    if not line.endswith("\n") or len(fields) != width + 1:
        raise ValueError("incomplete or malformed record")
    values = fields[1:]
    if any(
        not value.isascii() or not value.isdecimal() or len(value) > 20
        or int(value) >= 2**64
        for value in values
    ):
        raise ValueError("invalid unsigned integer")
    return tuple(map(int, values))


def audit(
    lines: Iterable[str], max_age_ms: int, labels: Mapping[int, Tuple[State, ...]]
) -> Audit:
    """Replay one framed session against independent labels keyed by sequence."""
    stream = None
    ended = False
    seen = set()
    pending = []
    failures = []
    for line in lines:
        tag = line.split(" ", 1)[0]
        try:
            if ended:
                raise ValueError("record after end")
            if stream is None:
                if tag != "E26_BEGIN":
                    raise ValueError("missing begin")
                version, _build, _source, epoch, generation = _record(line, 5)
                if version != 1:
                    raise ValueError("unsupported version")
                stream = Stream(epoch, generation, max_age_ms)
            elif tag == "E26_SAMPLE":
                epoch, generation, seq, ms, shot, query, capture, timer, valid, active = _record(line, 10)
                if query & ~int(ALL_QUERY_BITS) or (valid | active) & ~int(ALL_SIGNALS):
                    raise ValueError("unknown mask bit")
                stream.ingest(
                    Sample(epoch, generation, seq, ms, shot, Query(query),
                           capture, timer, Signal(valid), Signal(active))
                )
                result = stream.classify(ms)
                seen.add(seq)
                expected = labels.get(seq)
                if expected is None or State.UNKNOWN in expected:
                    pending.append("label_missing_or_unknown")
                elif result.idle and State.IDLE not in expected:
                    failures.append("false_idle")
                elif State.UNKNOWN in result.states:
                    pending.extend(result.reasons)
                elif set(result.states) != set(expected):
                    failures.append("label_mismatch")
            elif tag == "E26_END":
                last_seq, dropped, restored = _record(line, 3)
                if restored not in (0, 1, 2):
                    raise ValueError("invalid restoration outcome")
                ended = True
                if stream.latest is None or stream.latest.seq != last_seq or dropped:
                    pending.append("incomplete_samples")
                if restored == 0:
                    failures.append("restoration_failed")
                elif restored == 2:
                    pending.append("restoration_unconfirmed")
            else:
                raise ValueError("unexpected record")
        except ValueError as exc:
            pending.append(str(exc))
            break

    if not ended:
        pending.append("missing_end")
    if labels.keys() - seen:
        pending.append("label_without_sample")
    if failures:
        return Audit(Verdict.FAIL, tuple(dict.fromkeys(failures + pending)))
    if pending:
        return Audit(Verdict.UNCONFIRMED, tuple(dict.fromkeys(pending)))
    return Audit(Verdict.PASS, ())
