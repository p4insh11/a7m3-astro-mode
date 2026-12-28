"""A host-only presentation specification for E25 (no device access)."""
from dataclasses import dataclass
from itertools import product
from test_integration_contract import Controller, Settings, DEPENDENT

@dataclass(frozen=True)
class Display:
    ui: str
    image: str
    level: str

def display_state(state, panel, view, known=True):
    """Describe the proposed visual behavior, not a camera operation."""
    if not known:
        return Display("UNKNOWN", "UNKNOWN", "UNKNOWN")
    if state.mode == 0 or (panel == "EVF" and not state.evf):
        return Display("original", "original", "inactive")
    level = ("MED", "HIGH")[state.brightness]
    if state.mode == 1:
        return Display("red", "red", level)
    # Mode 2 preserves full-screen image inspection, including its UI.
    if view in ("playback", "magnify"):
        return Display("original", "original", "inactive")
    return Display("red", "original", level)

def test():
    n = 0
    for mode, bright, evf, bulb, panel, view in product(
        (0,1,2), (0,1), (0,1), (0,1),
        ("LCD","EVF"), ("shoot","menu","playback","magnify")):
        state = Settings(mode, bright, bulb, evf)
        d = display_state(state, panel, view)
        if mode==0 or (panel=="EVF" and evf==0):
            assert d==Display("original","original","inactive")
        elif mode==1:
            assert d.ui==d.image=="red"
            assert d.level==("MED","HIGH")[bright]
        elif view in ("playback","magnify"):
            assert d==Display("original","original","inactive")
        else:
            assert d.ui=="red" and d.image=="original"
            assert d.level==("MED","HIGH")[bright]
        # B门 dry-run state is deliberately unrelated to displayed colors.
        assert d==display_state(Settings(mode,bright,1-bulb,evf),panel,view)
        assert display_state(state,panel,view,False).ui=="UNKNOWN"
        n+=1

    # Confirmed preferences differ from actually acknowledged appearance.
    c=Controller(); c.open(1)
    c.begin(1,"mode"); c.move(1,2); c.confirm(1)
    assert display_state(c.applied,"LCD","shoot").ui=="original"
    job=c.dispatch()
    assert c.complete(*job,True)
    assert display_state(c.applied,"LCD","shoot").ui=="red"
    c.begin(1,"mode"); c.move(1,1); c.confirm(1)
    assert all(not c.enabled(f) for f in DEPENDENT)
    # OFF pending: previous appearance is not incorrectly shown as restored.
    assert display_state(c.applied,"LCD","shoot").ui=="red"
    job=c.dispatch()
    assert c.complete(*job,True)
    assert display_state(c.applied,"LCD","shoot").ui=="original"
    # If an acknowledgment fails, displayed state cannot be claimed.
    c.begin(1,"mode"); c.move(1,1); c.confirm(1)
    job=c.dispatch()
    assert not c.complete(*job,False)
    assert display_state(c.applied,"LCD","shoot",not c.failure).ui=="UNKNOWN"
    print(f"E25_DISPLAY_HOST_PASS {n} display combinations; pending/OFF/failure presentation checks; no device access")

if __name__=="__main__":
    test()
