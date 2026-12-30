"""In-memory fixtures for the installer/preview branches in the parity note."""
from copy import copy

from test_integration_contract import Controller


class DisplayBackend:
    def __init__(self):
        self.requested = 0
        self.verified = 0
        self.requests = []

    def apply(self, snapshot):
        mode = snapshot.mode
        desired = (0, 1, 3)[mode] + (snapshot.brightness if mode else 0)
        if desired == self.requested:
            return True
        self.requests.append(desired)
        if self.requested and desired and min(self.requested, desired) < 3:
            return False
        self.requested = desired
        if desired < 3:
            self.verified = desired
        return True

    def tick(self, *, update_ok=True, restore_ok=True):
        assert self.requested >= 3
        if update_ok:
            self.verified = self.requested
            return 0
        if restore_ok:
            self.requested = self.verified = 0
            return 1
        self.verified = None
        return 2


class Marker:
    def __init__(self):
        self.lc = Controller()
        self.owner = None
        self.phase = 0
        self.seq = 0
        self.err = False

    def open(self, view_owner):
        self.owner = view_owner
        self.lc.open(self.lc.generation + 1)

    def confirm(self, generation):
        before = self.lc.revision
        self.lc.confirm(generation)
        if self.lc.revision != before:
            self.seq += 1

    def event_exit(self, view_owner):
        if self.owner == view_owner:
            self.lc.close(self.lc.generation)
            self.owner = None

    def render_clear(self, view_owner):
        # preview.c: clear restores the view marker without calling e25_close.
        if self.owner == view_owner:
            self.owner = None


class Installer:
    def __init__(self, marker):
        self.marker = marker
        self.backend = DisplayBackend()
        self.seen = 0
        self.error = 0
        self.status = None

    def begin_wait(self):
        marker = self.marker
        if not self.error and not marker.phase and marker.owner is None and marker.seq != self.seen:
            self.seen = marker.seq
            return True
        return False

    def reread(self):
        marker = self.marker
        if marker.phase or marker.owner is not None or marker.err or marker.seq != self.seen:
            self.error = 1
            return None
        # Controller snapshots and drafts are immutable.
        return copy(marker.lc)

    def apply_and_write_back(self, local, *, before_write=None, status_ok=True):
        while not local.failure:
            job = local.dispatch()
            if job is None:
                break
            local.complete(*job, self.backend.apply(job[1]))
        if local.failure:
            self.error = 2
        if before_write is not None:
            before_write()
        # installer.c copies the full lifecycle block, excluding marker metadata.
        self.marker.lc = local
        if status_ok:
            self.status = self.backend.requested, self.error
        else:
            self.error = 2
