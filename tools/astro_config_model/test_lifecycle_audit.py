"""Host-only lifecycle evidence model. This is not a device runtime or loader.
All events and acknowledgments are synthetic observations. No file/device I/O.
"""
from dataclasses import dataclass, replace
from itertools import product
import unittest
from typing import Optional
from test_preferences import Preferences, DEFAULT, encode, inspect_record


@dataclass(frozen=True)
class Observation:
    session: int
    desired: Preferences
    record_status: str
    physical: Optional[Preferences] = None
    pending: bool = False
    asleep: bool = False
    fault: bool = False


def new_session(session, record):
    desired, status = inspect_record(record)
    return Observation(session, desired, status)


def report_request(o):
    # A reported request is not proof of a display change.
    if o.asleep or o.fault or o.record_status != 'valid':
        return o
    return replace(o, pending=True, physical=None)


def report_observation(o, session, actual, verified):
    if session != o.session or o.asleep or o.fault:
        return o
    if not verified or actual != o.desired or not o.pending:
        return replace(o, pending=False, physical=None, fault=True)
    return replace(o, pending=False, physical=actual)


def enter_sleep(o):
    # Previous observations do not establish the state of a sleeping display.
    return replace(o, asleep=True, pending=False, physical=None)


def leave_sleep(o):
    # Observability must be re-established, even without a power cycle.
    return replace(o, asleep=False, pending=False, physical=None)


def observation_fault(o):
    return replace(o, pending=False, physical=None, fault=True)


class LifecycleAuditTests(unittest.TestCase):
    def test_all_combinations_sleep_wake_and_fresh_session(self):
        for values in product(range(3), range(2), range(2), range(2)):
            pref = Preferences(*values)
            record = encode(pref)
            o = new_session(1, record)
            self.assertEqual(o.desired, pref)
            self.assertIsNone(o.physical)
            o = report_request(o)
            self.assertTrue(o.pending)
            self.assertIsNone(o.physical)
            o = report_observation(o, 1, pref, True)
            self.assertEqual(o.physical, pref)
            o = enter_sleep(o)
            self.assertTrue(o.asleep)
            self.assertIsNone(o.physical)
            o = leave_sleep(o)
            self.assertEqual(o.desired, pref)
            self.assertIsNone(o.physical)
            fresh = new_session(2, record)
            self.assertIsNone(fresh.physical)
            self.assertEqual(fresh.desired, pref)
            self.assertEqual(report_observation(fresh, 1, pref, True), fresh)

    def test_missing_corrupt_or_unknown_record(self):
        for record in (None, b'', b'bad', encode(DEFAULT)[:-1]):
            o = new_session(1, record)
            self.assertEqual(o.desired, DEFAULT)
            self.assertIsNone(o.physical)
            self.assertEqual(report_request(o), o)

    def test_fault_and_unverified_observation_never_credit_success(self):
        pref = Preferences(2, 1, 0, 0)
        start = report_request(new_session(1, encode(pref)))
        for actual, verified in ((pref, False), (DEFAULT, True), (DEFAULT, False)):
            o = report_observation(start, 1, actual, verified)
            self.assertTrue(o.fault)
            self.assertIsNone(o.physical)
            self.assertEqual(report_request(o), o)
        o = observation_fault(start)
        self.assertTrue(o.fault)
        self.assertIsNone(o.physical)
        self.assertEqual(report_observation(o, 1, pref, True), o)

    def test_sleep_while_pending(self):
        start = report_request(new_session(1, encode(Preferences(1))))
        o = enter_sleep(start)
        self.assertFalse(o.pending)
        self.assertIsNone(o.physical)
        self.assertEqual(report_observation(o, 1, start.desired, True), o)
        self.assertFalse(leave_sleep(o).pending)

    def test_stale_session_after_cold_boot_or_reset(self):
        for values in product(range(3), range(2), range(2), range(2)):
            first = Preferences(*values)
            for target in (DEFAULT, first):
                fresh = report_request(new_session(2, encode(target)))
                self.assertEqual(report_observation(fresh, 1, first, True), fresh)
                self.assertIsNone(fresh.physical)
                self.assertEqual(report_observation(fresh, 2, target, True).physical, target)


if __name__ == '__main__':
    unittest.main(verbosity=2)
