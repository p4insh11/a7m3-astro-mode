import unittest
import zlib

from persistence import (
    CRC, DEFAULT, HEADER, MAGIC, MAX_GENERATION, MAX_PAYLOAD, TARGET,
    Capture, FakeClock, Persistence, Phase, Preferences, Receipt,
    SimulatedStorage, Status, StorageError, decode, encode, select,
)
from stock_trace import Source, StockTrace


ON = Preferences(True, False)
BOTH = Preferences(True, True)


def record_with_payload(payload, version=2, target=TARGET, generation=1):
    data = HEADER.pack(MAGIC, version, target, len(payload), generation) + payload
    return data + CRC.pack(zlib.crc32(data))


class CodecTests(unittest.TestCase):
    def test_round_trip_full_generation_and_all_fields(self):
        for astro in (False, True):
            for bulb in (False, True):
                with self.subTest(astro=astro, bulb=bulb):
                    pref = Preferences(astro, bulb)
                    result = decode(encode(pref, MAX_GENERATION))
                    self.assertEqual((result.preferences, result.generation), (pref, MAX_GENERATION))

    def test_corruption_at_each_record_byte(self):
        raw = encode(BOTH, 4)
        for index in range(len(raw)):
            with self.subTest(index=index):
                corrupted = raw[:index] + bytes((raw[index] ^ 1,)) + raw[index + 1:]
                with self.assertRaises(ValueError):
                    decode(corrupted)

    def test_truncation_at_every_byte(self):
        raw = encode(BOTH, 4)
        for length in range(len(raw)):
            with self.subTest(length=length), self.assertRaises(ValueError):
                decode(raw[:length])

    def test_invalid_fields_lengths_and_target_even_with_valid_crc(self):
        records = [
            record_with_payload(b"\x02\x00"),
            record_with_payload(b"\x00\xff"),
            record_with_payload(b"\x01"),
            record_with_payload(b"\x01\x00\x00"),
            record_with_payload(bytes(MAX_PAYLOAD + 1), version=3),
            record_with_payload(b"\x00\x00", target=b"OTHER-00"),
            record_with_payload(b"\x00\x00", generation=0),
            record_with_payload(b"", version=0),
        ]
        for raw in records:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw)
        with self.assertRaises(ValueError):
            Preferences(1, False)

    def test_newest_compatible_valid_slot_wins(self):
        older = encode(ON, 1)
        newer = encode(BOTH, 2)
        self.assertEqual(select({"A": newer, "B": older}).slot, "A")
        self.assertEqual(select({"A": older, "B": newer}).slot, "B")
        self.assertEqual(select({"A": older, "B": newer[:-1]}).preferences, ON)

    def test_same_generation_same_effective_preferences(self):
        for version in (1, 2):
            choice = select({"A": encode(ON, 3, version), "B": encode(ON, 3)})
            self.assertFalse(choice.read_only)
            self.assertEqual(choice.preferences, ON)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.storage = SimulatedStorage()
        self.clock = FakeClock()
        self.ui = Persistence(self.storage, self.clock, 1)

    def cold_boot(self, session=2):
        return Persistence(self.storage, self.clock, session)

    def queue(self, preferences):
        self.ui.edit(preferences)
        self.ui.confirm()
        self.clock.advance(3)

    def run_idle(self):
        self.ui.observe(Capture.IDLE)
        self.ui.tick()

    def seed(self):
        self.queue(ON)
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)
        self.assertEqual(self.storage.trace, list(Phase))
        self.storage.trace.clear()

    def inject(self, target):
        def fail(phase):
            if phase is target:
                raise StorageError(phase.value)
        self.storage.hook = fail

    def test_each_cut_before_durable_publication_keeps_active_slot(self):
        for target in list(Phase)[:-1]:
            with self.subTest(target=target):
                self.setUp()
                self.seed()
                self.queue(BOTH)
                self.inject(target)
                original = dict(self.storage.published)
                self.run_idle()
                self.assertEqual(self.storage.published, original)
                self.assertEqual(self.storage.staged, b"")
                self.assertEqual(self.ui.status, Status.FAILED)
                boot = self.cold_boot()
                self.assertEqual((boot.selection.generation, boot.draft), (1, ON))
                self.assertTrue(boot.selection.stock_available)

    def test_interrupted_first_save_falls_back_to_stock(self):
        self.queue(BOTH)
        self.inject(Phase.PUBLISH)
        self.run_idle()
        boot = self.cold_boot()
        self.assertEqual(boot.draft, DEFAULT)
        self.assertTrue(boot.selection.stock_available)
        self.assertEqual(self.ui.status, Status.FAILED)

    def test_partial_write_and_readback_mismatch(self):
        for fault, last_phase in (("partial_write", Phase.WRITE), ("bad_readback", Phase.READBACK)):
            with self.subTest(fault=fault):
                self.setUp()
                self.seed()
                self.queue(BOTH)
                setattr(self.storage, fault, True)
                self.run_idle()
                self.assertEqual(self.storage.trace[-1], last_phase)
                self.assertEqual(self.ui.status, Status.FAILED)
                self.assertEqual(self.cold_boot().draft, ON)

    def test_lost_receipt_and_explicit_retry_rescan_both_slots(self):
        self.seed()
        self.queue(BOTH)
        self.inject(Phase.RECEIPT)
        self.run_idle()
        self.assertEqual(self.ui.status, Status.FAILED)
        boot = self.cold_boot()
        self.assertEqual((boot.selection.generation, boot.draft), (2, BOTH))
        self.assertEqual(boot.status, Status.LOADED)
        self.storage.hook = lambda phase: None
        self.ui.wake()
        self.ui.confirm()
        self.run_idle()
        self.assertEqual(self.ui.status, Status.FAILED)
        self.assertEqual(self.cold_boot().selection.generation, 2)
        self.ui.retry()
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)
        self.assertEqual(self.cold_boot().selection.generation, 3)

    def test_exact_receipt_identity_and_pre_durable_receipt_rejected(self):
        self.queue(ON)

        def check(phase):
            if phase is Phase.PUBLISH:
                self.assertFalse(self.ui.accept(Receipt(1, 1, 1)))
            if phase is Phase.RECEIPT:
                for receipt in (Receipt(7, 1, 1), Receipt(1, 7, 1), Receipt(1, 1, 7)):
                    self.assertFalse(self.ui.accept(receipt))
                self.assertEqual(self.ui.status, Status.WRITING)
        self.storage.hook = check
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)
        self.assertFalse(self.ui.accept(Receipt(1, 1, 1)))

    def test_suspend_after_durable_write_leaves_receipt_unconfirmed(self):
        self.queue(ON)

        def suspend_at_receipt(phase):
            if phase is Phase.RECEIPT:
                self.ui.suspend()
        self.storage.hook = suspend_at_receipt
        self.run_idle()
        self.assertEqual(self.ui.status, Status.FAILED)
        self.assertEqual(self.cold_boot().draft, ON)

    def test_conflict_and_unknown_version_are_preserved_read_only(self):
        for second in (encode(BOTH, 4), record_with_payload(b"future", version=3)):
            with self.subTest(second=second):
                self.storage.published = {"A": encode(ON, 4), "B": second}
                original = dict(self.storage.published)
                self.ui = self.cold_boot()
                self.assertEqual(self.ui.status, Status.READ_ONLY)
                self.assertEqual(self.ui.draft, DEFAULT)
                self.assertTrue(self.ui.selection.stock_available)
                self.queue(BOTH)
                self.ui.retry()
                self.run_idle()
                self.assertEqual(self.storage.published, original)
                self.assertEqual(self.storage.trace, [])

    def test_two_damaged_slots_default_without_rewrite(self):
        self.storage.published = {"A": encode(ON, 4)[:-1], "B": b"garbage"}
        original = dict(self.storage.published)
        boot = self.cold_boot()
        self.assertEqual(boot.draft, DEFAULT)
        self.assertTrue(boot.selection.stock_available)
        boot.wake()
        self.assertEqual(self.storage.published, original)
        self.assertEqual(self.storage.trace, [])

    def test_legacy_migrates_in_ram_until_explicit_confirmation(self):
        legacy = encode(ON, 3, version=1)
        self.storage.published["A"] = legacy
        self.ui = self.cold_boot()
        self.assertEqual(self.ui.draft, ON)
        self.run_idle()
        self.assertEqual(self.storage.trace, [])
        self.queue(ON)
        self.run_idle()
        self.assertEqual(decode(self.storage.published["B"]).version, 2)
        self.assertEqual(self.storage.published["A"], legacy)

    def test_generation_never_wraps(self):
        self.storage.published["A"] = encode(ON, MAX_GENERATION - 1)
        self.ui = self.cold_boot()
        self.queue(BOTH)
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)
        boot = self.cold_boot()
        self.assertEqual(boot.status, Status.READ_ONLY)
        self.assertEqual((boot.selection.generation, boot.draft), (MAX_GENERATION, BOTH))

    def test_quota_requests_no_automatic_retry_and_stock_stays_available(self):
        self.seed()
        self.storage.capacity = sum(map(len, self.storage.published.values()))
        self.queue(BOTH)
        self.run_idle()
        self.assertEqual(self.ui.error, "quota")
        self.assertEqual(self.ui.status, Status.FAILED)
        self.assertEqual(self.cold_boot().draft, ON)
        self.assertTrue(self.cold_boot().selection.stock_available)
        self.storage.capacity *= 3
        self.run_idle()
        self.assertEqual(self.storage.trace, [Phase.WRITE])
        self.ui.retry()
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)

    def test_draft_is_not_saved_and_confirmations_debounce(self):
        self.ui.edit(ON)
        self.clock.advance(5)
        self.run_idle()
        self.assertEqual(self.storage.trace, [])
        self.ui.confirm()
        self.clock.advance(2)
        self.ui.edit(BOTH)
        self.ui.confirm()
        self.clock.advance(2)
        self.run_idle()
        self.assertEqual(self.storage.trace, [])
        self.clock.advance(1)
        self.run_idle()
        self.assertEqual(self.storage.trace, list(Phase))
        self.assertEqual(self.cold_boot().draft, BOTH)

    def test_unconfirmed_edit_does_not_hitchhike_on_pending_save(self):
        self.queue(ON)
        self.ui.edit(BOTH)
        self.run_idle()
        self.assertEqual(self.cold_boot().draft, ON)
        self.assertEqual((self.ui.status, self.ui.draft), (Status.DRAFT, BOTH))

    def test_busy_unknown_and_stale_observations_defer(self):
        self.queue(BOTH)
        for state in Capture:
            if state is not Capture.IDLE:
                self.ui.observe(state)
                self.ui.tick()
                self.assertEqual(self.ui.status, Status.PENDING, state)
        self.ui.observe(Capture.IDLE)
        self.clock.advance(3)
        self.ui.tick()
        self.assertEqual(self.storage.trace, [])
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)

    def test_busy_at_publication_defers_and_discards_stage(self):
        self.seed()
        self.queue(BOTH)

        def start_capture(phase):
            if phase is Phase.PUBLISH:
                self.ui.observe(Capture.EXPOSURE)
        self.storage.hook = start_capture
        self.run_idle()
        self.assertEqual(self.ui.status, Status.PENDING)
        self.assertEqual(self.storage.staged, b"")
        self.assertEqual(self.cold_boot().draft, ON)
        self.storage.hook = lambda phase: None
        self.run_idle()
        self.assertEqual(self.ui.status, Status.SAVED)

    def test_exit_drops_pending_work_without_write(self):
        self.queue(BOTH)
        self.ui.exit()
        self.ui.wake()
        self.run_idle()
        self.assertEqual(self.storage.trace, [])
        self.assertEqual(self.cold_boot().draft, DEFAULT)

    def test_wake_checks_backend_and_requires_fresh_idle(self):
        self.seed()
        self.queue(BOTH)
        self.ui.observe(Capture.IDLE)
        self.ui.suspend()
        self.ui.tick()
        self.assertEqual(self.storage.trace, [])
        self.storage.ready = False
        self.ui.wake()
        self.run_idle()
        self.assertEqual(self.ui.status, Status.READ_ONLY)
        self.assertEqual(self.ui.selection.preferences, DEFAULT)
        self.assertTrue(self.ui.selection.stock_available)
        self.storage.ready = True
        self.ui.wake()
        self.ui.retry()
        self.ui.tick()
        self.assertEqual(self.storage.trace, [])
        self.run_idle()
        self.assertEqual(self.cold_boot().draft, BOTH)

    def test_disabled_backend_leaves_original_records_untouched(self):
        self.seed()
        previous = dict(self.storage.published)
        self.storage.enabled = False
        boot = self.cold_boot()
        self.assertEqual(boot.draft, DEFAULT)
        self.assertTrue(boot.selection.stock_available)
        self.assertEqual(self.storage.published, previous)
        self.assertEqual(self.storage.trace, [])

    def test_long_session_alternates_slots_across_wakes_and_reboots(self):
        for generation in range(1, 65):
            prefs = BOTH if generation % 2 else ON
            self.queue(prefs)
            self.ui.suspend()
            self.clock.advance(1800)
            self.ui.wake()
            self.ui.tick()
            self.assertEqual(self.ui.status, Status.PENDING)
            self.run_idle()
            self.assertEqual(self.ui.status, Status.SAVED)
            boot = self.cold_boot(generation + 1)
            self.assertEqual(boot.draft, prefs)
            self.assertEqual(boot.selection.generation, generation)
            self.assertEqual(boot.selection.slot, "A" if generation % 2 else "B")
            if generation % 8 == 0:
                self.ui = boot


class StockTraceTests(unittest.TestCase):
    def test_astro_events_cannot_carry_preferences_into_stock_writes(self):
        trace = StockTrace()
        trace.menu_exit(Source.STOCK, 4)
        trace.menu_exit(Source.ASTRO, 7)
        trace.conditional_save(Source.ASTRO, True, True)
        trace.after_set(Source.ASTRO, 0xB1, 0)
        self.assertEqual(trace.writes, [(0x01070AF9, 4), (0x01070AF9, 4)])

    def test_stock_paths_keep_original_requests_and_predicates(self):
        trace = StockTrace()
        trace.menu_exit(Source.STOCK, 2)
        trace.conditional_save(Source.STOCK, True, False)
        trace.conditional_save(Source.STOCK, False, True)
        trace.conditional_save(Source.STOCK, True, True)
        trace.after_set(Source.STOCK, 0xB2, 0)
        trace.after_set(Source.STOCK, 0xB1, 1)
        trace.after_set(Source.STOCK, 0xB1, 0)
        self.assertEqual(trace.writes, [(0x01070AF9, 2), (0x010708B9, 1), (0x01071BAF, 0)])
