"""Host-only SD card scenarios using in-memory cards and a manual clock.

The fake commits in memory on a successful receipt. This does not validate
physical card endurance, power-loss atomicity or camera filesystem compatibility.
"""
from dataclasses import dataclass, replace
from typing import Optional
import unittest

from test_preferences import Preferences, encode, inspect_record
from test_session_preferences import (
    DEBOUNCE_MS, confirm, observe_idle, observe_save_result, reopen, retry,
)


@dataclass
class FakeClock:
    now_ms: int = 0

    def advance(self, ms):
        self.now_ms += ms


@dataclass(eq=False)
class FakeCard:
    record: Optional[bytes] = None
    ready_at: int = 0
    read_only: bool = False
    free_bytes: Optional[int] = None
    short_write: bool = False
    sync_fails: bool = False
    attempts: int = 0
    candidate: Optional[bytes] = None

    def stage(self, data):
        self.attempts += 1
        if self.read_only:
            return 'read-only'
        if self.free_bytes is not None and self.free_bytes < len(data):
            return 'card full'
        self.candidate = data[:-1] if self.short_write else data
        if len(self.candidate) != len(data):
            return 'short write'
        return None


class CardSession:
    """Synthetic events around the existing preference session model."""

    def __init__(self, clock, slots, selected_slot, previous_record=None):
        self.clock = clock
        self.slots = slots
        self.selected_slot = selected_slot
        self.bound_card = None
        self.state = reopen(previous_record)
        self.error = None
        self.closed = False

    def confirm(self, prefs):
        self.state = confirm(self.state, prefs, self.clock.now_ms)

    def observe_idle(self, shooting=False, card_busy=False):
        if self.closed or self.state.pending is not None:
            return
        now = self.clock.now_ms
        due = observe_idle(self.state, now, busy=shooting or card_busy)
        if due.pending is None:
            self.state = due
            return

        card = self.slots.get(self.selected_slot)
        if self.bound_card is not None and card is not self.bound_card:
            self.state = due
            self.receive_result('bound card missing or replaced')
            return
        if card is None or now < card.ready_at:
            return

        self.bound_card = card
        self.state = due
        error = card.stage(encode(due.pending))
        if error is not None:
            self.receive_result(error)

    def receive_result(self, error=None):
        if self.state.pending is None:
            return
        card = self.bound_card
        if error is None:
            if self.slots.get(self.selected_slot) is not card:
                error = 'bound card missing or replaced'
            elif card.sync_fails:
                error = 'sync failed'
            else:
                card.record = card.candidate
        if card is not None:
            card.candidate = None
        self.error = error
        self.state = observe_save_result(self.state, error is None, self.clock.now_ms)

    def retry(self):
        self.state = retry(self.state, self.clock.now_ms)

    def exit(self):
        self.closed = True
        if self.bound_card is not None:
            self.bound_card.candidate = None
        self.state = replace(self.state, pending=None, dirty_since=None)


class CardScenarioTests(unittest.TestCase):
    def setUp(self):
        self.old = Preferences(1, 1, 0, 0)
        self.new = Preferences(2, 0, 0, 1)
        self.clock = FakeClock()
        self.primary = FakeCard(encode(self.old))
        self.slots = {1: self.primary}
        self.session = CardSession(self.clock, self.slots, 1, self.primary.record)

    def confirm_and_wait(self):
        self.session.confirm(self.new)
        self.clock.advance(DEBOUNCE_MS)

    def assert_previous_record(self):
        self.assertEqual(self.session.state.saved, self.old)
        self.assertEqual(self.primary.record, encode(self.old))

    def assert_failed(self, error):
        self.assertEqual(self.session.error, error)
        self.assertTrue(self.session.state.last_save_failed)
        self.assertIsNone(self.session.state.pending)
        self.assertIsNone(self.primary.candidate)
        self.assert_previous_record()

    def test_no_card_leaves_request_unsubmitted(self):
        self.slots.clear()
        self.session = CardSession(self.clock, self.slots, 1)
        self.confirm_and_wait()
        self.session.observe_idle()
        self.assertIsNone(self.session.bound_card)
        self.assertIsNone(self.session.state.pending)
        self.assertIsNone(self.session.state.saved)
        self.assertIsNone(self.session.error)
        self.assertEqual(self.session.state.confirmed, self.new)
        self.assertIsNotNone(self.session.state.dirty_since)

    def test_card_is_used_only_after_it_is_ready(self):
        self.primary.ready_at = DEBOUNCE_MS * 2
        secondary = FakeCard()
        self.slots[2] = secondary
        self.confirm_and_wait()
        self.clock.advance(DEBOUNCE_MS - 1)
        self.session.observe_idle()
        self.assertIsNone(self.session.bound_card)
        self.assertIsNone(self.session.state.pending)
        self.assertEqual(self.primary.attempts, 0)
        self.assertEqual(secondary.attempts, 0)
        self.assert_previous_record()

        self.clock.advance(1)
        self.session.observe_idle()
        self.assertIs(self.session.bound_card, self.primary)
        self.assertEqual(self.primary.attempts, 1)
        self.assert_previous_record()
        self.session.receive_result()
        self.assertEqual(self.session.state.saved, self.new)
        self.assertEqual(inspect_record(self.primary.record), (self.new, 'valid'))

    def test_two_cards_never_fall_back_or_retry_on_replacement(self):
        secondary = FakeCard(encode(Preferences(0, 1)))
        secondary_record = secondary.record
        self.slots[2] = secondary
        self.confirm_and_wait()
        self.session.observe_idle()
        self.assertIs(self.session.bound_card, self.primary)
        self.assertEqual(self.session.state.pending, self.new)

        del self.slots[1]
        self.session.receive_result()
        self.assert_failed('bound card missing or replaced')
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle()
        self.assertEqual(self.primary.attempts, 1)
        self.assertEqual(secondary.attempts, 0)

        replacement = FakeCard()
        self.slots[1] = replacement
        self.session.retry()
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle()
        self.assert_failed('bound card missing or replaced')
        self.assertEqual(replacement.attempts, 0)
        self.assertEqual(secondary.attempts, 0)
        self.assertEqual(secondary.record, secondary_record)

        self.slots[1] = self.primary
        self.session.retry()
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle()
        self.session.receive_result()
        self.assertEqual(self.primary.attempts, 2)
        self.assertEqual(self.session.state.saved, self.new)
        self.assertEqual(secondary.attempts, 0)

    def test_read_only_and_full_cards_report_failure(self):
        for field, value, error in (
            ('read_only', True, 'read-only'),
            ('free_bytes', len(encode(self.new)) - 1, 'card full'),
        ):
            with self.subTest(error=error):
                card = FakeCard(encode(self.old))
                setattr(card, field, value)
                self.primary = card
                self.slots[1] = card
                self.session = CardSession(self.clock, self.slots, 1, card.record)
                self.confirm_and_wait()
                self.session.observe_idle()
                self.assert_failed(error)
                self.assertEqual(card.attempts, 1)

    def test_short_write_and_sync_failure_require_explicit_retry(self):
        for field, error in (('short_write', 'short write'), ('sync_fails', 'sync failed')):
            with self.subTest(error=error):
                card = FakeCard(encode(self.old))
                setattr(card, field, True)
                self.primary = card
                self.slots[1] = card
                self.session = CardSession(self.clock, self.slots, 1, card.record)
                self.confirm_and_wait()
                self.session.observe_idle()
                self.session.receive_result()
                self.assert_failed(error)

                setattr(card, field, False)
                self.clock.advance(10 * DEBOUNCE_MS)
                self.session.observe_idle()
                self.assertEqual(card.attempts, 1)
                self.assert_failed(error)

                self.session.retry()
                self.clock.advance(DEBOUNCE_MS - 1)
                self.session.observe_idle()
                self.assertEqual(card.attempts, 1)
                self.clock.advance(1)
                self.session.observe_idle()
                self.assertEqual(card.attempts, 2)
                self.assertEqual(self.session.state.pending, self.new)
                self.assert_previous_record()
                self.session.receive_result()
                self.assertIsNone(self.session.error)
                self.assertFalse(self.session.state.last_save_failed)
                self.assertEqual(self.session.state.saved, self.new)
                self.assertEqual(inspect_record(card.record), (self.new, 'valid'))

    def test_shooting_and_card_busy_each_block_submission(self):
        self.confirm_and_wait()
        self.session.observe_idle(shooting=True)
        self.assertIsNone(self.session.state.pending)
        self.assertEqual(self.primary.attempts, 0)
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle(card_busy=True)
        self.assertIsNone(self.session.state.pending)
        self.assertEqual(self.primary.attempts, 0)
        self.assert_previous_record()

        self.session.observe_idle()
        self.assertEqual(self.primary.attempts, 1)
        self.assertEqual(self.session.state.pending, self.new)

    def test_reentry_and_new_confirmation_keep_first_request_in_flight(self):
        latest = Preferences(1, 0, 1)
        self.confirm_and_wait()
        self.session.observe_idle()
        self.session.observe_idle()
        self.session.confirm(latest)
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle()
        self.assertEqual(self.primary.attempts, 1)
        self.assertEqual(self.session.state.pending, self.new)
        self.assertEqual(self.primary.candidate, encode(self.new))
        self.assert_previous_record()

        self.session.receive_result()
        self.assertEqual(self.session.state.saved, self.new)
        self.assertEqual(self.session.state.confirmed, latest)
        self.session.observe_idle()
        self.assertEqual(self.primary.attempts, 2)
        self.assertEqual(self.session.state.pending, latest)
        self.assertEqual(self.session.state.saved, self.new)
        self.session.receive_result()
        self.assertEqual(self.session.state.saved, latest)
        self.assertEqual(inspect_record(self.primary.record), (latest, 'valid'))

    def test_exit_discards_unsubmitted_confirmation_and_ignores_receipt(self):
        self.session.confirm(self.new)
        self.session.exit()
        self.clock.advance(DEBOUNCE_MS)
        self.session.observe_idle()
        self.session.receive_result()
        self.assertEqual(self.primary.attempts, 0)
        self.assertIsNone(self.session.state.pending)
        self.assertIsNone(self.session.state.dirty_since)
        self.assert_previous_record()

    def test_exit_discards_staged_candidate_before_receipt(self):
        self.confirm_and_wait()
        self.session.observe_idle()
        self.assertEqual(self.primary.candidate, encode(self.new))
        self.session.exit()
        self.session.receive_result()
        self.session.observe_idle()
        self.assertEqual(self.primary.attempts, 1)
        self.assertIsNone(self.session.state.pending)
        self.assertIsNone(self.primary.candidate)
        self.assert_previous_record()


if __name__ == '__main__':
    unittest.main(verbosity=2)
