"""Host-only integration reference. No camera I/O or firmware binding."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Settings:
    mode: int = 0  # 0 off, 1 full, 2 UI only
    brightness: int = 0  # 0 medium, 1 high
    bulb_dry: int = 0  # simulated request only
    evf: int = 0  # 0 original colors, 1 warm display preference

LIMITS = {"mode": 3, "brightness": 2, "bulb_dry": 2, "evf": 2}
DEPENDENT = frozenset(("brightness", "evf"))

class Controller:
    def __init__(self):
        self.generation = 0
        self.owner = None
        self.draft = None
        self.confirmed = Settings()
        self.applied = Settings()
        self.revision = 0
        self.applied_revision = 0
        self.inflight = None
        self.failure = False

    def open(self, generation):
        if generation > self.generation:
            self.generation = generation
            self.owner = generation
            self.draft = None

    def enabled(self, field):
        return field in LIMITS and (field not in DEPENDENT or self.confirmed.mode != 0)

    def begin(self, generation, field):
        if self.owner == generation and self.enabled(field):
            self.draft = (field, getattr(self.confirmed, field))

    def move(self, generation, delta):
        if self.owner == generation and self.draft:
            field, value = self.draft
            if not self.enabled(field):
                return
            self.draft = (field, (value + delta) % LIMITS[field])

    def confirm(self, generation):
        if self.owner != generation or not self.draft or self.failure:
            return
        field, value = self.draft
        self.draft = None
        if not self.enabled(field):
            return
        changed = replace(self.confirmed, **{field: value})
        if changed != self.confirmed:
            self.confirmed = changed
            self.revision += 1

    def close(self, generation):
        if self.owner == generation:
            self.owner = None
            self.draft = None

    def dispatch(self):
        # Serialize physical operations. Coalesce only requests not dispatched.
        if not self.failure and self.inflight is None and self.applied_revision != self.revision:
            self.inflight = self.revision, self.confirmed
        return self.inflight

    def complete(self, revision, verified_snapshot, ok):
        if self.inflight is None or self.inflight[0] != revision:
            return False
        expected = self.inflight[1]
        self.inflight = None
        if not ok or verified_snapshot != expected:
            # Unknown physical state: don't claim successful recovery or retry blindly.
            self.failure = True
            return False
        # Even an older in-flight revision may actually have changed the backend.
        # Record the verified result, then dispatch latest confirmed snapshot.
        self.applied = verified_snapshot
        self.applied_revision = revision
        return True

def run():
    count = 0
    # Different input sources are symbolic; their equivalence is a test hypothesis.
    for field, delta, committed, exit_class, when in product(
            LIMITS, (-31, -1, 1, 32), (False, True),
            ("menu", "shutter", "playback", "mode", "external", "destroy"),
            ("before", "after")):
        c = Controller()
        if field in DEPENDENT:
            c.confirmed = c.applied = Settings(mode=1)
        c.open(1)
        c.begin(1, field)
        c.move(1, delta)
        if committed:
            c.confirm(1)
        expected = delta % LIMITS[field] if committed else 0
        if when == "before":
            job = c.dispatch()
            if job:
                assert c.complete(*job, True)
        c.close(1)
        c.open(2)
        # Late old callback / duplicate owner must not affect new editor.
        c.begin(2, field)
        c.open(2)
        c.close(1)
        c.confirm(1)
        assert c.owner == 2 and c.draft == (field, expected)
        if when == "after":
            job = c.dispatch()
            if job:
                assert c.complete(*job, True)
        assert c.confirmed == c.applied and getattr(c.confirmed, field) == expected, exit_class
        count += 1

    # Burst while a prior revision is in flight. Actual state and target differ
    # until the latest request is physically verified.
    c = Controller()
    c.open(1); c.begin(1, "mode"); c.move(1, 1); c.confirm(1)
    first = c.dispatch()
    c.begin(1, "mode"); c.move(1, 1); c.confirm(1)
    c.begin(1, "brightness"); c.move(1, 1); c.confirm(1)
    c.begin(1, "bulb_dry"); c.move(1, 1); c.confirm(1)
    assert c.dispatch() == first
    assert c.complete(*first, True) and c.applied.mode == 1 and c.confirmed.mode == 2
    latest = c.dispatch()
    assert latest[1] == Settings(2, 1, 1)
    assert not c.complete(*first, True)
    c.close(1); c.open(2)
    assert c.complete(*latest, True)
    assert c.applied == c.confirmed

    # A failed completion cannot be represented as stock or as a new success.
    c.begin(2, "mode"); c.move(2, 1); c.confirm(2)
    job = c.dispatch()
    assert not c.complete(*job, False)
    assert c.failure and c.dispatch() is None and c.applied != c.confirmed
    # User-visible dependent controls: OFF disables changes, not preferences.
    dependency_count = 0
    for mode, brightness, evf, exit_kind in product(
            (1, 2), (0, 1), (0, 1), ("menu", "half_shutter", "playback", "magnify", "wheel")):
        c = Controller()
        c.open(1)
        for field in DEPENDENT:
            assert not c.enabled(field)
            c.begin(1, field); c.move(1, 1); c.confirm(1)
            assert c.draft is None and c.revision == 0
        c.begin(1, "mode"); c.move(1, mode); c.confirm(1)
        assert all(c.enabled(field) for field in DEPENDENT)
        for field, value in (("brightness", brightness), ("evf", evf)):
            c.begin(1, field); c.move(1, value); c.confirm(1)
        # An unconfirmed preference change is discarded on exit.
        c.begin(1, "brightness"); c.move(1, 1)
        c.close(1); c.open(2)
        assert c.confirmed == Settings(mode, brightness, 0, evf), exit_kind
        # OFF is noted in the UI while remembering both subordinate preferences.
        c.begin(2, "mode"); c.move(2, -mode); c.confirm(2)
        revision = c.revision
        assert c.confirmed == Settings(0, brightness, 0, evf)
        for field in DEPENDENT:
            assert not c.enabled(field)
            c.begin(2, field); c.move(2, 1); c.confirm(2)
        assert c.revision == revision
        c.close(2); c.open(3)
        c.begin(3, "mode"); c.move(3, 3-mode); c.confirm(3)
        assert c.confirmed == Settings(3-mode, brightness, 0, evf)
        assert all(c.enabled(field) for field in DEPENDENT)
        job = c.dispatch()
        assert job and c.complete(*job, True) and c.applied == c.confirmed
        dependency_count += 1

    print(f"E25_DEPENDENCY_HOST_PASS {dependency_count} preference/exit combinations; OFF disables editing; reopening retains preferences")
    print(f'E25_INTEGRATION_HOST_PASS {count} cases; serialized backend, wheel bursts, multiple fields, late events, failed recovery; no device access')

if __name__ == "__main__":
    run()
