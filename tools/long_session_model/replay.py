"""Bounded JSON-lines trace and independent label checks over the same reducer."""

import json
from collections import deque
from dataclasses import dataclass
from typing import Optional, Tuple

from tools.e26_capture_model.model import Verdict
from tools.long_session_model.model import Model


class Run:
    def __init__(self, max_age_ms=100, capacity=1024):
        if max_age_ms < 0 or capacity < 1:
            raise ValueError("invalid trace limits")
        self.model = Model(max_age_ms)
        self.capacity = capacity
        self.records = deque(maxlen=capacity)
        self.sequence = 0

    def event(self, kind, *, advance=0, epoch=None, **data):
        model = self.model
        ms = model.clock.milliseconds + advance
        epoch = model.epoch if epoch is None else epoch
        seq = self.sequence + 1
        record = json.dumps([seq, ms, epoch, kind, data], sort_keys=True)
        # Live execution uses the same JSON value types as replay.
        outcome = model.apply(ms, epoch, kind, json.loads(record)[4])
        self.sequence = seq
        self.records.append(record)
        return outcome

    def export(self):
        begin = json.dumps(["begin", 1, self.model.max_age_ms])
        end = json.dumps(["end", self.sequence, self.sequence - len(self.records)])
        return "\n".join([begin, *self.records, end, ""])


@dataclass(frozen=True)
class Audit:
    verdict: Verdict
    reasons: Tuple[str, ...]
    model: Optional[Model]


def replay(trace, labels=None, required=()):
    """Labels map event sequence to expected top-level snapshot fields or outcome.

    Required points must be labeled, independently of whatever trace survived.
    Complete unlabeled traces can reconstruct state but cannot establish a pass.
    """
    labels = {} if labels is None else labels
    reasons = []
    mismatches = []
    seen = set()
    model = None
    if not trace.endswith("\n"):
        reasons.append("truncated")
    try:
        lines = trace.splitlines()
        begin, version, max_age_ms = json.loads(lines[0])
        if begin != "begin" or version != 1 or type(max_age_ms) is not int or max_age_ms < 0:
            raise ValueError("invalid header")
        model = Model(max_age_ms)
        footer = json.loads(lines[-1])
        if isinstance(footer, list) and len(footer) == 3 and footer[0] == "end" and footer[2] != 0:
            return Audit(Verdict.UNCONFIRMED, ("dropped_or_incomplete",), None)
        last = 0
        ended = False
        for line in lines[1:]:
            row = json.loads(line)
            if ended:
                raise ValueError("data after footer")
            if row[0] == "end":
                ended = True
                if row != ["end", last, 0]:
                    reasons.append("dropped_or_incomplete")
                continue
            seq, ms, epoch, kind, data = row
            if (type(seq) is not int or seq != last + 1 or type(ms) is not int
                    or type(epoch) is not int or not isinstance(data, dict)):
                raise ValueError("invalid sequence or event")
            outcome = model.apply(ms, epoch, kind, data)
            last = seq
            if seq in labels and labels[seq]:
                seen.add(seq)
                actual = dict(model.snapshot(), outcome=outcome)
                for field, expected in labels[seq].items():
                    if field not in actual or actual[field] != expected:
                        mismatches.append("event {}: {}".format(seq, field))
        if not ended:
            reasons.append("missing_footer")
    except (ValueError, TypeError, IndexError, KeyError, AttributeError):
        reasons.append("invalid_trace")
    if not labels or seen != set(labels) or not set(required) <= seen:
        reasons.append("missing_labels")
    # A malformed stream cannot establish its state. Mismatches in a valid
    # replayed prefix still identify concrete contradictory observations.
    if mismatches:
        return Audit(Verdict.FAIL, tuple(mismatches + reasons), None if reasons else model)
    if reasons:
        return Audit(Verdict.UNCONFIRMED, tuple(reasons),
                     model if reasons == ["missing_labels"] else None)
    return Audit(Verdict.PASS, (), model)
