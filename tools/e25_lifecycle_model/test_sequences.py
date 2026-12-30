"""Offline UI reference regression. No camera connection or device code."""
from itertools import product
from test_integration_contract import Controller, Settings
from test_display_contract import display_state

STATES = tuple(Settings(*args) for args in product(range(3), range(2), range(2), range(2)))

def edit(c, generation, field, value, confirm=True):
    c.begin(generation, field)
    c.move(generation, value - getattr(c.confirmed, field))
    if confirm:
        c.confirm(generation)

def verify_transition(start, target, order, timing):
    c = Controller()
    c.confirmed = c.applied = start
    c.open(1)
    # Set the display mode before dependent controls; if OFF is the final
    # state, use an active mode to adjust remembered preferences first.
    active = target.mode or start.mode or 1
    edit(c, 1, "mode", active)
    first = c.dispatch() if timing == "inflight" else None
    for field in order:
        edit(c, 1, field, getattr(target, field))
    edit(c, 1, "mode", target.mode)
    # Make an abandoned edit and close before acknowledging the last request.
    edit(c, 1, "bulb_dry", 1 - target.bulb_dry, False)
    c.close(1)
    c.open(2)
    c.begin(2, "bulb_dry")
    c.move(2, 1)
    pending = c.draft
    c.move(1, 31)
    c.begin(1, "mode")
    c.open(1)
    c.confirm(1)
    c.close(1)
    assert c.owner == 2 and c.draft == pending
    c.close(2)
    assert c.confirmed == target and c.draft is None
    if first:
        assert c.complete(*first, True)
        assert c.applied == first[1]
    while c.applied_revision != c.revision:
        job = c.dispatch()
        assert job and c.complete(*job, True)
    assert c.applied == c.confirmed == target
    c.open(3)
    assert c.enabled("brightness") == (target.mode != 0)
    assert c.enabled("evf") == (target.mode != 0)
    for panel, view in product(("LCD", "EVF"), ("shoot","menu","playback","magnify")):
        d = display_state(c.applied, panel, view)
        original = target.mode == 0 or (panel == "EVF" and not target.evf)
        original |= target.mode == 2 and view in ("playback","magnify")
        assert (d.ui == "original") == original
        assert (d.image == "red") == (not original and target.mode == 1)
    # A new host model is a new volatile session, independent of the last one.
    assert Controller().confirmed == Settings()

def test():
    n = 0
    for start, target, order, timing in product(
        STATES, STATES,
        (("brightness","evf","bulb_dry"), ("bulb_dry","evf","brightness")),
        ("coalesced", "inflight")):
        verify_transition(start, target, order, timing)
        n += 1

    failures = 0
    for wrong_snapshot in (False, True):
        for target in STATES:
            if target.mode == 0:
                continue
            c = Controller()
            c.open(1)
            edit(c, 1, "mode", target.mode)
            job = c.dispatch()
            edit(c, 1, "brightness", target.brightness)
            edit(c, 1, "evf", target.evf)
            edit(c, 1, "bulb_dry", target.bulb_dry)
            revision = c.revision
            ack = Settings() if wrong_snapshot else job[1]
            assert not c.complete(job[0], ack, wrong_snapshot)
            assert c.failure and c.dispatch() is None
            c.close(1); c.open(2)
            edit(c, 2, "mode", 0)
            assert c.revision == revision
            assert display_state(c.applied,"LCD","shoot",not c.failure).ui == "UNKNOWN"
            failures += 1
    print(f"E25_SEQUENCES_HOST_PASS {n} ordered state transitions; {failures} mismatch/failure scenarios; no device access")

if __name__ == "__main__":
    test()
