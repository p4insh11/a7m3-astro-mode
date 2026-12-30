"""Host recovery contract using synthetic records and receipts only."""
from itertools import product
import unittest

from tools.astro_config_model.test_preferences import Preferences, encode, inspect_record
from test_integration_contract import Controller, Settings
from test_sequences import edit


class RecoverySession:
    """Test adapter that scopes controller receipts to a session and wake cycle."""

    def __init__(self, session, record, save_failed=False):
        self.session = session
        self.cycle = 1
        self.asleep = False
        preferences, self.record_status = inspect_record(record)
        if save_failed and record is None:
            self.record_status = 'save_failed'
        self.menu = Controller()
        self.menu.confirmed = Settings(
            mode=preferences.mode, brightness=preferences.brightness,
            evf=preferences.evf, bulb_dry=preferences.bulb_test,
        )
        self.menu.applied = None
        self.menu.open(self.cycle)

    def confirm(self):
        if self.asleep or self.menu.owner != self.cycle or self.menu.draft is None:
            return
        revision = self.menu.revision
        self.menu.confirm(self.cycle)
        if self.menu.draft is None and self.menu.revision == revision:
            # Explicit confirmation of the restored value can request verification.
            self.menu.revision += 1

    def dispatch(self):
        if self.asleep:
            return None
        request = self.menu.dispatch()
        if request is not None:
            return self.session, self.cycle, request

    def complete(self, receipt, verified=True):
        session, cycle, request = receipt
        if self.asleep or (session, cycle) != (self.session, self.cycle):
            return False
        return self.menu.complete(*request, verified)

    def sleep(self):
        self.asleep = True
        self.menu.close(self.cycle)
        self.menu.inflight = None
        self.menu.applied = None
        self.menu.applied_revision = self.menu.revision

    def wake(self):
        self.cycle += 1
        self.asleep = False
        self.menu.open(self.cycle)


class ConfigPreferencesRecoveryTests(unittest.TestCase):
    def assert_unverified(self, session):
        self.assertIsNone(session.menu.applied)
        self.assertIsNone(session.menu.inflight)
        self.assertIsNone(session.menu.draft)
        self.assertIsNone(session.dispatch())

    def confirm_restored(self, session):
        session.menu.begin(session.cycle, 'mode')
        session.confirm()
        request = session.dispatch()
        self.assertIsNotNone(request)
        self.assertIsNone(session.menu.applied)
        return request

    def test_saved_preferences_require_local_confirmation_and_receipt(self):
        for values in product(range(3), range(2), range(2), range(2)):
            with self.subTest(values=values):
                preferences = Preferences(*values)
                record = encode(preferences)
                previous = RecoverySession(1, record)
                stale = self.confirm_restored(previous)
                self.assertTrue(previous.complete(stale))
                session = RecoverySession(2, record)
                expected = Settings(mode=preferences.mode, brightness=preferences.brightness,
                                    evf=preferences.evf, bulb_dry=preferences.bulb_test)
                self.assertEqual(session.record_status, 'valid')
                self.assertEqual(session.menu.confirmed, expected)
                self.assert_unverified(session)
                session.confirm()
                self.assert_unverified(session)
                receipt = self.confirm_restored(session)
                self.assertEqual(stale[2], receipt[2])
                self.assertFalse(session.complete(stale))
                self.assertEqual(session.dispatch(), receipt)
                self.assertTrue(session.complete(receipt))
                self.assertEqual(session.menu.applied, expected)

    def test_new_session_discards_draft_pending_request_and_applied_snapshot(self):
        record = encode(Preferences(1, 1, 0, 1))
        old = RecoverySession(1, record)
        edit(old.menu, old.cycle, 'evf', 1)
        applied = old.dispatch()
        self.assertTrue(old.complete(applied))
        edit(old.menu, old.cycle, 'mode', 2)
        pending = old.dispatch()
        edit(old.menu, old.cycle, 'brightness', 0, confirm=False)
        self.assertEqual(old.menu.draft, ('brightness', 0))

        fresh = RecoverySession(2, record)
        expected = Settings(mode=1, brightness=1, bulb_dry=1)
        self.assertEqual(fresh.menu.confirmed, expected)
        self.assertNotEqual(old.menu.confirmed, expected)
        self.assertNotEqual(old.menu.applied, expected)
        self.assert_unverified(fresh)

        receipt = self.confirm_restored(fresh)
        self.assertEqual(applied[2][0], receipt[2][0])
        self.assertFalse(fresh.complete(applied))
        self.assertFalse(fresh.complete(pending))
        self.assertEqual(fresh.dispatch(), receipt)
        self.assertIsNone(fresh.menu.applied)
        self.assertTrue(fresh.complete(receipt))
        self.assertEqual(fresh.menu.applied, expected)

    def test_missing_invalid_and_failed_first_save_use_unverified_defaults(self):
        record = encode(Preferences(2, 1, 1, 1))
        bad_checksum = record[:-1] + bytes([record[-1] ^ 1])
        for data, save_failed, status in (
            (None, False, 'missing'),
            (record[:-1], False, 'invalid'),
            (bad_checksum, False, 'invalid'),
            (None, True, 'save_failed'),
        ):
            with self.subTest(status=status, data=data):
                session = RecoverySession(2, data, save_failed)
                self.assertEqual(session.record_status, status)
                self.assertEqual(session.menu.confirmed, Settings())
                self.assert_unverified(session)
                self.assertFalse(session.complete(self.confirm_restored(session), verified=False))
                self.assertTrue(session.menu.failure)
                self.assert_unverified(session)

    def test_failed_later_save_recovers_last_valid_record(self):
        session = RecoverySession(2, encode(Preferences(2, 1, 0, 1)), save_failed=True)
        self.assertEqual(session.record_status, 'valid')
        self.assertEqual(session.menu.confirmed, Settings(mode=2, brightness=1, bulb_dry=1))
        self.assert_unverified(session)

    def test_sleep_wake_preserves_preferences_and_invalidates_runtime_evidence(self):
        for pending in (False, True):
            with self.subTest(pending=pending):
                session = RecoverySession(1, encode(Preferences(1, 1, 1, 1)))
                applied = self.confirm_restored(session)
                self.assertTrue(session.complete(applied))
                obsolete = applied
                if pending:
                    edit(session.menu, session.cycle, 'mode', 2)
                    obsolete = session.dispatch()
                    self.assertIsNotNone(obsolete)
                expected = session.menu.confirmed
                edit(session.menu, session.cycle, 'brightness', 0, confirm=False)
                session.sleep()
                self.assertEqual(session.menu.confirmed, expected)
                self.assert_unverified(session)
                self.assertFalse(session.complete(obsolete))
                session.wake()
                self.assertEqual(session.menu.confirmed, expected)
                self.assert_unverified(session)
                current = self.confirm_restored(session)
                self.assertFalse(session.complete(obsolete))
                self.assertEqual(session.dispatch(), current)
                self.assertIsNone(session.menu.applied)
                self.assertTrue(session.complete(current))
                self.assertEqual(session.menu.applied, expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
