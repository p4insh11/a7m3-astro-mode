"""Temporary host-directory tests for preference file fault scenarios.
Never writes a camera, raw device, SD card, firmware or user configuration.
This is not a production storage adapter or a real power-loss test.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import os
import unittest
from test_preferences import Preferences, DEFAULT, encode, inspect_record
from test_lifecycle_audit import (new_session, enter_sleep, leave_sleep,
                                  report_request, report_observation,
                                  observation_fault)


class HostRecoveryTests(unittest.TestCase):
    def test_interrupted_candidate_never_changes_existing_host_file(self):
        old = Preferences(1, 1, 0, 0)
        new = Preferences(2, 0, 0, 1)
        with TemporaryDirectory(prefix='astro-test-') as temp:
            path = Path(temp) / 'preferences.test'
            candidate = Path(temp) / 'candidate.test'
            path.write_bytes(encode(old))
            for cut in range(len(encode(new))):
                candidate.write_bytes(encode(new)[:cut])
                self.assertEqual(inspect_record(path.read_bytes()), (old, 'valid'))
                self.assertEqual(inspect_record(candidate.read_bytes()), (DEFAULT, 'invalid'))
            candidate.write_bytes(encode(new))
            self.assertEqual(inspect_record(candidate.read_bytes()), (new, 'valid'))
            os.replace(candidate, path)  # host temporary directory only
            self.assertEqual(inspect_record(path.read_bytes()), (new, 'valid'))

    def test_missing_or_corrupted_host_file_does_not_count_as_saved(self):
        with TemporaryDirectory(prefix='astro-test-') as temp:
            path = Path(temp) / 'preferences.test'
            self.assertFalse(path.exists())
            self.assertEqual(inspect_record(None), (DEFAULT, 'missing'))
            path.write_bytes(b'invalid')
            self.assertEqual(inspect_record(path.read_bytes()), (DEFAULT, 'invalid'))

    def test_repeated_synthetic_sleep_and_cold_sessions(self):
        values = [Preferences(*v) for v in product(range(3), range(2), range(2), range(2))]
        for session in range(1, 1001):
            target = values[session % len(values)]
            o = new_session(session, encode(target))
            self.assertIsNone(o.physical)
            o = report_request(o)
            o = report_observation(o, session, target, True)
            self.assertEqual(o.physical, target)
            for _ in range(3):
                o = leave_sleep(enter_sleep(o))
                self.assertIsNone(o.physical)
                self.assertEqual(o.desired, target)
                o = report_request(o)
                o = report_observation(o, session, target, True)
                self.assertEqual(o.physical, target)
            if session % 5 == 0:
                o = observation_fault(o)
                self.assertIsNone(o.physical)
                self.assertEqual(report_request(o), o)


if __name__ == '__main__':
    unittest.main(verbosity=2)
