import itertools
import struct
import unittest
import zlib

from sd_config import (
    Activity, Card, CardKey, DEFAULT, FakeClock, Phase, Preferences, ReadStatus,
    Session, decode, encode, read_card,
)


OLD = Preferences(1)
NEW = Preferences(1, 1)
THIRD = Preferences(0, 1)
SAMPLE = bytes.fromhex("41374346020000001c0000000100000001000000935b6f70454e4421")
LEGACY_SAMPLE = bytes.fromhex(
    '4137434601000000240000000200000001000000000000000100000055db044b454e4421'
)


def change_word(record, offset, value):
    changed = bytearray(record)
    struct.pack_into('<I', changed, offset, value)
    struct.pack_into('<I', changed, 20, zlib.crc32(changed[:20]))
    return bytes(changed)


class CodecTests(unittest.TestCase):
    def test_fixed_sample_and_all_field_combinations(self):
        self.assertEqual(encode(NEW), SAMPLE)
        self.assertEqual(decode(SAMPLE), NEW)
        for fields in itertools.product(range(2), repeat=2):
            p = Preferences(*fields)
            self.assertEqual(decode(encode(p)), p)
        self.assertEqual(decode(encode(THIRD)), THIRD)

    def test_truncation_and_bit_flips(self):
        for length in range(len(SAMPLE)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                decode(SAMPLE[:length])
        for offset in range(len(SAMPLE)):
            for bit in range(8):
                changed = bytearray(SAMPLE)
                changed[offset] ^= 1 << bit
                with self.subTest(offset=offset, bit=bit), self.assertRaises(ValueError):
                    decode(changed)

    def test_invalid_input_types_and_values(self):
        for p in (Preferences(True), Preferences(-1), Preferences(2),
                  Preferences(0, 2), Preferences(0, True)):
            with self.subTest(p=p), self.assertRaises(ValueError):
                encode(p)

    def test_read_matrix_and_no_automatic_write(self):
        cases = (
            ('valid', SAMPLE, ReadStatus.VALID, NEW),
            ('missing', None, ReadStatus.MISSING, DEFAULT),
            ('empty', b'', ReadStatus.DAMAGED, DEFAULT),
            ('truncated', SAMPLE[:-1], ReadStatus.DAMAGED, DEFAULT),
            ('trailing', SAMPLE + b'x', ReadStatus.DAMAGED, DEFAULT),
            ('oversized', SAMPLE + bytes(4096), ReadStatus.DAMAGED, DEFAULT),
            ('magic', change_word(SAMPLE, 0, 0), ReadStatus.DAMAGED, DEFAULT),
            ('length', change_word(SAMPLE, 8, 27), ReadStatus.DAMAGED, DEFAULT),
            ('end', SAMPLE[:-4] + b'end!', ReadStatus.DAMAGED, DEFAULT),
            ('checksum', SAMPLE[:20] + bytes(4) + b'END!', ReadStatus.DAMAGED, DEFAULT),
            ('legacy version', LEGACY_SAMPLE, ReadStatus.UNSUPPORTED, DEFAULT),
            ('version', change_word(SAMPLE, 4, 3), ReadStatus.UNSUPPORTED, DEFAULT),
        ) + tuple(
            ('field ' + str(offset), change_word(SAMPLE, offset, 3),
             ReadStatus.DAMAGED, DEFAULT) for offset in (12, 16)
        )
        for name, data, state, expected in cases:
            with self.subTest(name=name):
                clock = FakeClock()
                card = Card(CardKey(1, 'a', 1), formal=data, temporary=SAMPLE)
                session = Session(clock, {1: card}, 1)
                self.assertEqual((session.read_status, session.current), (state, expected))
                self.assertEqual(session.saved, NEW if state == ReadStatus.VALID else None)
                self.assertIsNone(session.due)
                session.activity = Activity.IDLE
                clock.advance(2000)
                session.step()
                self.assertEqual((card.formal, card.temporary), (data, SAMPLE))

    def test_unavailable_reads(self):
        key = CardKey(1, 'a', 1)
        for card in (None, Card(key, ready=False), Card(key, read_error=True),
                     Card(None, formal=SAMPLE)):
            with self.subTest(card=card):
                self.assertEqual(read_card(card), (ReadStatus.INCOMPLETE, DEFAULT))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.card = Card(CardKey(1, 'a', 1), formal=encode(OLD))
        self.other = Card(CardKey(2, 'b', 1), formal=encode(THIRD))
        self.cards = {1: self.card, 2: self.other}
        self.session = Session(self.clock, self.cards, 1)
        self.session.activity = Activity.IDLE

    def start(self, value=NEW):
        self.session.confirm(value)
        self.clock.advance(1500)
        self.session.step()
        return self.session.transaction.request

    def reach(self, phase):
        for _ in Phase:
            if self.session.transaction.phase == phase:
                return
            self.session.step()
        self.fail('phase not reached')

    def test_debounce_draft_same_value_and_return_to_saved(self):
        session = self.session
        session.confirm(OLD)
        session.draft = NEW
        session.close_menu()
        self.assertIsNone(session.due)
        session.confirm(NEW)
        self.clock.advance(1000)
        session.confirm(THIRD)
        self.clock.advance(1000)
        session.confirm(THIRD)
        self.clock.advance(499)
        session.step()
        self.assertIsNone(session.transaction)
        self.clock.advance(1)
        session.step()
        self.assertEqual(session.transaction.request.snapshot, THIRD)

        session.exit()
        self.setUp()
        self.session.confirm(NEW)
        self.session.confirm(OLD)
        self.clock.advance(1500)
        self.session.step()
        self.assertIsNone(self.session.transaction)

    def test_busy_and_missing_coordination_at_start_and_publication(self):
        session = self.session
        session.confirm(NEW)
        self.clock.advance(1500)
        for activity in set(Activity) - {Activity.IDLE}:
            session.activity = activity
            session.step()
            self.assertIsNone(session.transaction)
        session.activity = Activity.IDLE
        for device_capable, coordinated in ((False, True), (True, False)):
            self.card.publish_supported = device_capable
            session.coordinated = coordinated
            session.step()
            self.assertIsNone(session.transaction)
        session.coordinated = True
        session.step()
        self.reach(Phase.PUBLISH)
        session.activity = Activity.EXPOSURE
        session.step()
        self.assertEqual(self.card.formal, encode(OLD))
        self.assertEqual(session.transaction.phase, Phase.PUBLISH)
        session.activity = Activity.IDLE
        session.step()
        self.assertEqual(self.card.formal, SAMPLE)
        self.assertEqual(session.saved, OLD)

    def test_queued_confirmation_and_exact_ack(self):
        first = self.start()
        self.session.confirm(THIRD)
        self.clock.advance(1500)
        self.assertFalse(self.session.acknowledge(first))
        self.reach(Phase.ACK)
        self.assertEqual(self.card.formal, SAMPLE)
        self.assertEqual(self.session.saved, OLD)
        self.assertTrue(self.session.acknowledge(first))
        self.assertEqual((self.session.saved, self.session.current), (NEW, THIRD))
        self.session.step()
        second = self.session.transaction.request
        self.assertNotEqual(first.number, second.number)
        self.reach(Phase.ACK)
        self.assertFalse(self.session.acknowledge(first))
        self.assertTrue(self.session.acknowledge(second))
        self.assertFalse(self.session.acknowledge(second))
        self.assertEqual(self.session.saved, THIRD)

    def test_same_value_as_in_flight_snapshot_does_not_write_twice(self):
        first = self.start()
        self.session.confirm(THIRD)
        self.session.confirm(NEW)
        self.clock.advance(1500)
        self.reach(Phase.ACK)
        self.assertTrue(self.session.acknowledge(first))
        self.session.step()
        self.assertIsNone(self.session.transaction)

    def test_all_io_failure_boundaries_and_latched_retry(self):
        failures = (
            (Phase.CREATE, 'temporary create failed'),
            (Phase.CREATE, 'temporary cleanup failed'),
            (Phase.WRITE, 'short write'),
            (Phase.WRITE, 'card full'),
            (Phase.FILE_SYNC, 'file sync failed'),
            (Phase.CLOSE, 'close failed'),
            (Phase.CHECK_TEMP, 'temporary reread failed'),
            (Phase.PUBLISH, 'replace failed'),
            (Phase.METADATA_SYNC, 'metadata sync failed'),
            (Phase.CHECK_FORMAL, 'formal reread failed'),
        )
        for phase, fault in failures:
            with self.subTest(phase=phase, fault=fault):
                self.setUp()
                request = self.start() if phase != Phase.CREATE else None
                if phase == Phase.CREATE:
                    self.card.temporary = b'previous uncommitted data'
                    self.session.confirm(NEW)
                    self.clock.advance(1500)
                else:
                    self.reach(phase)
                self.session.step(fault)
                published = phase in (Phase.METADATA_SYNC, Phase.CHECK_FORMAL)
                self.assertEqual(self.session.failure, fault)
                self.assertEqual(self.session.commit_unknown, published)
                self.assertEqual(self.card.formal, SAMPLE if published else encode(OLD))
                self.assertEqual(self.session.saved, OLD)
                self.assertEqual(self.session.current, NEW)
                if request is not None:
                    self.assertFalse(self.session.acknowledge(request))
                if fault == 'short write':
                    self.assertEqual(self.card.temporary, SAMPLE[:-1])
                self.clock.advance(2000)
                self.session.step()
                self.assertIsNone(self.session.transaction)
                self.assertTrue(self.session.retry())
                self.assertEqual(self.session.saved, OLD)
                self.clock.advance(1499)
                self.session.step()
                self.assertIsNone(self.session.transaction)
                self.clock.advance(1)
                self.session.step()
                self.reach(Phase.ACK)
                self.assertTrue(self.session.acknowledge(self.session.transaction.request))
                self.assertEqual(self.session.saved, NEW)
                self.assertIsNone(self.card.temporary)

    def test_changed_temporary_and_formal_are_detected(self):
        self.start()
        self.reach(Phase.CHECK_TEMP)
        self.card.temporary = SAMPLE[:-1]
        self.session.step()
        self.assertEqual(self.session.failure, 'temporary verification failed')

        self.setUp()
        self.card.formal = None
        self.session = Session(self.clock, self.cards, 1)
        self.session.activity = Activity.IDLE
        self.start()
        self.reach(Phase.PUBLISH)
        self.card.formal = encode(THIRD)
        self.session.step()
        self.assertEqual(self.card.formal, encode(THIRD))
        self.assertTrue(self.session.retry())
        self.clock.advance(1500)
        self.session.step()
        self.assertTrue(self.session.replacement_required)
        self.assertIsNone(self.session.transaction)

    def test_exit_before_and_after_publication_and_generation_isolation(self):
        for boundary in (Phase.PUBLISH, Phase.ACK):
            with self.subTest(boundary=boundary):
                self.setUp()
                old = self.start()
                self.reach(boundary)
                self.session.exit()
                self.session.step()
                self.assertFalse(self.session.acknowledge(old))
                published = boundary == Phase.ACK
                self.assertEqual(self.session.commit_unknown, published)
                self.assertEqual(self.card.formal, SAMPLE if published else encode(OLD))
                self.session = Session(self.clock, self.cards, 1)
                self.session.activity = Activity.IDLE
                self.assertEqual(self.session.current, NEW if published else OLD)
                new = self.start(THIRD if published else NEW)
                self.assertEqual(old.number, new.number)
                self.reach(Phase.ACK)
                self.assertFalse(self.session.acknowledge(old))
                self.assertTrue(self.session.acknowledge(new))

    def test_exit_cancels_debouncing_without_flushing(self):
        self.session.confirm(NEW)
        self.session.exit()
        self.clock.advance(1500)
        self.session.step()
        self.assertEqual(self.card.formal, encode(OLD))
        self.assertIsNone(self.card.temporary)

    def test_cards_are_bound_by_slot_identity_and_mount_generation(self):
        for key in (None, CardKey(1, 'replacement', 1), CardKey(1, 'a', 2)):
            with self.subTest(key=key):
                self.setUp()
                self.start()
                self.reach(Phase.PUBLISH)
                self.session.sleep()
                self.cards[1] = Card(key, formal=encode(THIRD))
                self.session.step()
                self.assertFalse(self.session.frozen)
                self.session.wake()
                self.assertTrue(self.session.frozen)
                self.assertFalse(self.session.retry())
                self.assertEqual(self.session.current, NEW)
                self.assertEqual(self.card.formal, encode(OLD))
                self.assertEqual(self.other.formal, encode(THIRD))
                self.assertIsNone(self.other.temporary)
                self.session.select(2)
                self.assertEqual(self.session.current, THIRD)
                self.assertIsNone(self.session.due)

    def test_lost_mount_freezes_even_when_same_key_returns(self):
        self.start()
        del self.cards[1]
        self.session.step()
        self.cards[1] = self.card
        self.assertTrue(self.session.frozen)
        self.assertFalse(self.session.retry())
        self.session.step()
        self.assertEqual(self.card.formal, encode(OLD))

    def test_sleep_defers_io_and_wake_requires_fresh_idle_state(self):
        self.start()
        self.reach(Phase.PUBLISH)
        self.session.sleep()
        self.session.step()
        self.session.wake()
        self.session.step()
        self.assertEqual(self.card.formal, encode(OLD))
        self.session.activity = Activity.IDLE
        self.session.step()
        self.assertEqual(self.card.formal, SAMPLE)

    def test_read_only_loads_but_requires_retry_when_writability_returns(self):
        self.card.writable = False
        self.assertEqual(self.session.current, OLD)
        self.session.confirm(NEW)
        self.clock.advance(1500)
        self.session.step()
        self.assertEqual(self.session.failure, 'read-only card')
        self.assertEqual(self.card.formal, encode(OLD))
        self.assertIsNone(self.card.temporary)
        self.card.writable = True
        self.session.step()
        self.assertIsNone(self.session.transaction)
        self.assertTrue(self.session.retry())

    def test_delayed_card_prompts_conflict_and_requires_separate_authorization(self):
        for keep in (False, True):
            with self.subTest(keep=keep):
                self.setUp()
                self.card.ready = False
                self.session = Session(self.clock, self.cards, 1)
                self.session.activity = Activity.IDLE
                self.assertEqual(self.session.current, DEFAULT)
                self.session.confirm(NEW)
                self.clock.advance(1500)
                self.session.step()
                self.assertIsNone(self.session.binding)
                self.card.ready = True
                self.session.step()
                self.assertTrue(self.session.conflict)
                self.session.resolve_conflict(keep)
                self.assertEqual(self.session.current, NEW if keep else OLD)
                self.session.step()
                self.assertIsNone(self.session.transaction)
                if keep:
                    self.session.authorize_replacement()
                    self.clock.advance(1500)
                    self.session.step()
                    self.reach(Phase.ACK)
                    self.assertTrue(self.session.acknowledge(self.session.transaction.request))
                    self.assertEqual(self.card.formal, SAMPLE)

    def test_read_error_recovery_without_edits_loads_selected_card(self):
        self.card.read_error = True
        self.session = Session(self.clock, self.cards, 1)
        self.assertEqual(self.session.read_status, ReadStatus.INCOMPLETE)
        self.card.read_error = False
        self.session.step()
        self.assertEqual(self.session.current, OLD)
        self.assertIsNone(self.session.due)

    def test_damaged_requires_authorization_and_unknown_version_blocks_it(self):
        for data, supported in ((b'bad', True), (change_word(SAMPLE, 4, 3), False),
                                (LEGACY_SAMPLE, False)):
            with self.subTest(supported=supported):
                self.setUp()
                self.card.formal = data
                self.session = Session(self.clock, self.cards, 1)
                self.session.activity = Activity.IDLE
                self.session.confirm(NEW)
                self.clock.advance(1500)
                self.session.step()
                self.assertEqual(self.card.formal, data)
                self.assertIsNone(self.session.transaction)
                self.session.authorize_replacement()
                self.clock.advance(1500)
                self.session.step()
                if supported:
                    self.reach(Phase.ACK)
                    self.assertTrue(self.session.acknowledge(self.session.transaction.request))
                    self.assertEqual(self.card.formal, SAMPLE)
                else:
                    self.assertIsNone(self.session.transaction)
                    self.assertEqual(self.card.formal, data)

    def test_first_save_ignores_stale_temp_and_reports_saved_only_after_receipt(self):
        self.card.formal = None
        self.card.temporary = SAMPLE
        self.session = Session(self.clock, self.cards, 1)
        self.session.activity = Activity.IDLE
        self.assertFalse(self.session.current_is_saved)
        self.session.confirm(DEFAULT)
        self.clock.advance(1500)
        self.session.step()
        self.assertEqual(self.card.temporary, SAMPLE)
        request = self.start(THIRD)
        self.reach(Phase.ACK)
        self.assertEqual(self.card.formal, encode(THIRD))
        self.assertFalse(self.session.current_is_saved)
        self.assertTrue(self.session.acknowledge(request))
        self.assertTrue(self.session.current_is_saved)

    def test_unknown_commit_refuses_retry_until_same_card_can_be_read(self):
        self.start()
        self.reach(Phase.CHECK_FORMAL)
        self.card.read_error = True
        self.session.step()
        self.session.confirm(OLD)
        self.assertTrue(self.session.commit_unknown)
        self.assertFalse(self.session.current_is_saved)
        self.assertFalse(self.session.retry())
        self.card.read_error = False
        self.assertTrue(self.session.retry())
        self.assertFalse(self.session.current_is_saved)
        self.clock.advance(1500)
        self.session.step()
        self.reach(Phase.ACK)
        self.assertTrue(self.session.acknowledge(self.session.transaction.request))
        self.assertTrue(self.session.current_is_saved)
        self.assertEqual(self.card.formal, encode(OLD))
