"""Host-only preference lifecycle experiment for the A7M3 field-use scenario.
Synthetic clock, save observations and media events only; no device, card,
filesystem, firmware or runtime loading interface.
"""
from dataclasses import dataclass, replace
from typing import Optional
import unittest
from test_preferences import Preferences, DEFAULT, encode, inspect_record

DEBOUNCE_MS = 1500


@dataclass(frozen=True)
class Session:
    saved: Optional[Preferences] = None
    confirmed: Preferences = DEFAULT
    dirty_since: Optional[int] = None
    pending: Optional[Preferences] = None
    last_save_failed: bool = False


def reopen(record):
    pref, status = inspect_record(record)
    return Session(saved=pref if status == 'valid' else None, confirmed=pref)


def confirm(s, pref, now_ms):
    encode(pref)  # use existing host-format validation
    if pref == s.confirmed:
        return s
    return replace(s, confirmed=pref, dirty_since=now_ms)


def observe_idle(s, now_ms, busy=False):
    # An observation that a save would be due is not a storage operation.
    if busy or s.pending is not None or s.dirty_since is None:
        return s
    if now_ms - s.dirty_since < DEBOUNCE_MS or s.last_save_failed:
        return s
    if s.confirmed == s.saved:
        return replace(s, dirty_since=None)
    return replace(s, pending=s.confirmed)


def observe_save_result(s, success, now_ms):
    if s.pending is None:
        return s
    if not success:
        return replace(s, pending=None, last_save_failed=True)
    saved = s.pending
    dirty = None if saved == s.confirmed else s.dirty_since
    return replace(s, saved=saved, pending=None, dirty_since=dirty,
                   last_save_failed=False)


def retry(s, now_ms):
    # Explicit synthetic retry after a reported error, not a write loop.
    if not s.last_save_failed or s.pending is not None:
        return s
    return replace(s, last_save_failed=False, dirty_since=now_ms)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.old = Preferences(1, 1, 0, 0)
        self.new = Preferences(2, 0, 0, 1)
        self.session = reopen(encode(self.old))

    def test_same_value_no_save(self):
        self.assertEqual(confirm(self.session, self.old, 0), self.session)
        self.assertEqual(observe_idle(self.session, 5000), self.session)

    def test_rapid_changes_coalesce(self):
        s = confirm(self.session, self.new, 10)
        s = confirm(s, Preferences(2, 1), 1000)
        self.assertIsNone(observe_idle(s, 2499).pending)
        self.assertEqual(observe_idle(s, 2500).pending, Preferences(2, 1))

    def test_revert_before_save(self):
        s = confirm(confirm(self.session, self.new, 0), self.old, 100)
        s = observe_idle(s, 1600)
        self.assertIsNone(s.pending)
        self.assertIsNone(s.dirty_since)

    def test_exposure_or_card_busy_defers_save(self):
        s = confirm(self.session, self.new, 0)
        for now in range(0, 600001, 1000):
            s = observe_idle(s, now, busy=True)
            self.assertIsNone(s.pending)
            self.assertEqual(s.saved, self.old)
        s = observe_idle(s, 600001)
        self.assertEqual(s.pending, self.new)
        self.assertEqual(s.saved, self.old)

    def test_failure_preserves_last_save_then_explicit_retry(self):
        s = observe_idle(confirm(self.session, self.new, 0), 1500)
        s = observe_save_result(s, False, 1600)
        self.assertEqual(s.saved, self.old)
        self.assertTrue(s.last_save_failed)
        self.assertIsNone(observe_idle(s, 25000).pending)
        s = observe_idle(retry(s, 25000), 26500)
        s = observe_save_result(s, True, 26600)
        self.assertEqual(s.saved, self.new)
        self.assertIsNone(s.dirty_since)

    def test_new_confirmation_during_pending_save(self):
        s = observe_idle(confirm(self.session, self.new, 0), 1500)
        latest = Preferences(1, 0)
        s = confirm(s, latest, 1600)
        s = observe_save_result(s, True, 1700)
        self.assertEqual(s.saved, self.new)
        self.assertEqual(s.confirmed, latest)
        self.assertEqual(observe_idle(s, 3100).pending, latest)

    def test_cold_session_before_and_after_acknowledged_save(self):
        s = observe_idle(confirm(self.session, self.new, 0), 1500)
        self.assertEqual(reopen(encode(s.saved)).confirmed, self.old)
        s = observe_save_result(s, True, 1600)
        self.assertEqual(reopen(encode(s.saved)).confirmed, self.new)
        self.assertIsNone(reopen(None).saved)
        self.assertEqual(reopen(b'bad').confirmed, DEFAULT)


if __name__ == '__main__':
    unittest.main(verbosity=2)
