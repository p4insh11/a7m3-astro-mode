"""Host-only reference contract. No camera, firmware access, or native event IDs."""
from dataclasses import dataclass
from typing import Optional
from itertools import product

@dataclass
class Model:
    owner: Optional[int] = None
    draft: Optional[int] = None
    desired: int = 0
    applied: int = 0
    revision: int = 0
    applied_revision: int = 0

    def open(self, generation):
        self.owner = generation
        self.draft = None

    def edit(self, generation, value):
        if self.owner == generation and value in (0, 1, 2):
            self.draft = value

    def confirm(self, generation):
        if self.owner == generation and self.draft is not None:
            if self.desired != self.draft:
                self.desired = self.draft
                self.revision += 1
            self.draft = None

    def close(self, generation):
        # Any exit/destruction discards unconfirmed editor changes only.
        if self.owner == generation:
            self.owner = None
            self.draft = None

    def backend_ack(self, revision, value, success):
        # An old completion must never overwrite a newer request.
        if success and revision == self.revision and value == self.desired:
            self.applied = value
            self.applied_revision = revision

def test():
    exits = ('menu', 'half_shutter', 'playback', 'fn', 'custom', 'unknown', 'owner_destroyed')
    count = 0
    for (initial, target, confirmed, exit_event, ack_first) in product(range(3), range(3), (False, True), exits, (False, True)):
        m = Model(desired=initial, applied=initial)
        m.open(1)
        m.edit(1, target)
        if confirmed:
            m.confirm(1)
        if ack_first:
            m.backend_ack(m.revision, m.desired, True)
        m.close(1)
        # All exits are equivalent for confirmed state; no button-specific commits.
        expected = target if confirmed else initial
        assert m.desired == expected, exit_event
        m.open(2)
        m.close(1)  # late old-owner callback
        m.confirm(1)
        assert m.owner == 2 and m.desired == expected
        m.backend_ack(m.revision, m.desired, True)
        assert m.applied == expected
        count += 1

    m = Model()
    m.open(1); m.edit(1, 1); m.confirm(1)
    old = m.revision
    m.edit(1, 2); m.confirm(1)
    m.backend_ack(old, 1, True)
    assert m.applied == 0 and m.desired == 2
    m.backend_ack(m.revision, 2, False)
    assert m.applied == 0 and m.desired == 2
    m.backend_ack(m.revision, 2, True)
    assert m.applied == 2
    print(f'E25_HOST_PASS {count} lifecycle cases; stale and failed acknowledgments rejected; no device access')

if __name__ == '__main__':
    test()
