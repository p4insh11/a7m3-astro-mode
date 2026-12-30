"""Host-only assertions for a stop/drain/restore observation contract."""
from dataclasses import dataclass, replace
import unittest


@dataclass(frozen=True)
class Review:
    enumerated: frozenset
    stopped: frozenset
    identity_ok: bool = True
    mapping_ok: bool = True
    deadline_ok: bool = True
    active_calls: int = 0
    bytes_verified: bool = True
    stock_verified: bool = True

    def can_inspect_quiescent_state(self, reenumerated):
        return (self.identity_ok and self.mapping_ok and self.deadline_ok
                and bool(self.enumerated)
                and self.enumerated == self.stopped == reenumerated)

    def can_confirm_restoration(self, reenumerated):
        return (self.can_inspect_quiescent_state(reenumerated)
                and not self.active_calls
                and self.bytes_verified and self.stock_verified)


class QuiescenceContract(unittest.TestCase):
    tasks = frozenset({1, 2})
    ready = Review(tasks, tasks)

    def test_partial_stop_and_new_thread_do_not_qualify(self):
        self.assertFalse(replace(self.ready, stopped=frozenset({1}))
                         .can_inspect_quiescent_state(self.tasks))
        self.assertFalse(self.ready.can_inspect_quiescent_state(self.tasks | {3}))

    def test_stopped_call_is_not_a_drained_call(self):
        pending = replace(self.ready, active_calls=1)
        self.assertTrue(pending.can_inspect_quiescent_state(self.tasks))
        self.assertFalse(pending.can_confirm_restoration(self.tasks))

    def test_unknown_identity_deadline_or_readback_remain_unconfirmed(self):
        for field in ("identity_ok", "mapping_ok", "deadline_ok",
                      "bytes_verified", "stock_verified"):
            with self.subTest(field=field):
                self.assertFalse(replace(self.ready, **{field: False})
                                 .can_confirm_restoration(self.tasks))
        self.assertTrue(self.ready.can_confirm_restoration(self.tasks))
