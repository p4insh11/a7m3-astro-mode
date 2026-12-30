import unittest

from tools.astro_config_model.sd_config import DEFAULT, Phase, Preferences, encode
from tools.e26_capture_model.model import ALL_QUERY_BITS, ALL_SIGNALS, Signal, Verdict
from tools.long_session_model.replay import Run, replay


OLD = Preferences(1)
NEW = Preferences(1, 1)
LATEST = Preferences(0, 1)


class LongSessionTest(unittest.TestCase):
    def setUp(self):
        self.run = Run()
        self.event = self.run.event
        self.model = self.run.model
        self.seq = 0
        self.generation = 0

    @property
    def session(self):
        return self.model.session

    def card(self, slot=1, volume="A", mount=1, **data):
        return self.event("card", slot=slot, volume=volume, mount=mount, **data)

    def start(self, formal=OLD, **data):
        self.card(formal=encode(formal).hex() if formal is not None else None, **data)
        self.event("enable", slot=1)

    def edit(self, preferences=NEW):
        self.event("menu")
        self.event("draft", values=[preferences.astro_mode, preferences.bulb_test])
        return self.event("confirm")

    def source(self):
        self.generation += 1
        self.seq = 0
        self.event("capture_source", generation=self.generation)

    def sample(self, active=0, valid=ALL_SIGNALS, query=ALL_QUERY_BITS, **data):
        self.seq += 1
        return self.event("sample", generation=self.generation, seq=self.seq,
                          shot=data.pop("shot", 0), active=int(active),
                          valid=int(valid), query=int(query), **data)

    def step(self, **data):
        return self.event("step", coordinated=True, **data)

    def staged(self, preferences=NEW):
        self.edit(preferences)
        self.source()
        self.sample(advance=1500)
        for _ in range(5):
            self.step()
        self.assertEqual(self.session.transaction.phase, Phase.PUBLISH)

    def ack(self, number=1, **data):
        return self.event("save_ack", number=number, slot=1, volume="A", mount=1, **data)

    def publish(self):
        self.sample()
        self.assertEqual(self.step(), "published")

    def test_l01_l02_l03_interval_long_exposure_through_drain(self):
        self.start()
        self.edit()
        self.source()
        phases = (
            Signal.SELF_TIMER | Signal.INTERVAL_SESSION | Signal.INTERVAL_WAIT,
            Signal.S1 | Signal.EXPOSURE | Signal.INTERVAL_SESSION,
            Signal.EXPOSURE | Signal.CARD_ACTIVE | Signal.INTERVAL_SESSION,
            Signal.INTERVAL_SESSION | Signal.INTERVAL_WAIT,
            Signal.EXPOSURE | Signal.CARD_ACTIVE,
            Signal.CARD_PENDING,
        )
        for busy in phases:
            self.assertEqual(self.sample(busy, advance=50), "busy")
            self.assertEqual(self.step(), "gate_busy")
        self.sample()
        self.assertEqual(self.step(), "waiting")
        # Time may exceed 32-bit device tick range. Start an independent stream.
        self.source()
        self.sample(advance=2**32)
        for _ in range(5):
            self.step()
        self.assertEqual(self.step(), "publish_recheck")
        self.publish()
        self.assertEqual(self.model.save_status, "unknown")
        self.assertEqual(self.ack(), "stale_save_ack")
        self.step()
        self.step()
        self.assertEqual(self.ack(), "saved")
        self.assertEqual(self.model.cards[1].formal, encode(NEW))

    def test_l03_busy_or_hidden_start_invalidates_first_publish_check(self):
        for active, shot in ((Signal.CARD_ACTIVE, 0), (0, 1)):
            with self.subTest(active=active, shot=shot):
                self.setUp()
                self.start()
                self.staged()
                self.sample(active, shot=shot)
                self.sample(shot=shot)
                self.assertEqual(self.step(), "publish_recheck")
                self.assertEqual(self.model.cards[1].formal, encode(OLD))
                self.sample(shot=shot)
                self.assertEqual(self.step(), "published")

    def test_l03_missing_stale_wrong_source_and_discontinuous_samples(self):
        self.start()
        self.edit()
        self.assertEqual(self.step(advance=1500), "gate_unknown")
        self.source()
        self.assertEqual(self.sample(query=0), "unknown")
        self.assertEqual(self.sample(valid=Signal.S1), "unknown")
        self.assertEqual(self.sample(), "idle")
        self.assertEqual(self.event("step"), "gate_uncoordinated")
        self.assertEqual(self.step(advance=101), "gate_unknown")
        self.assertEqual(self.sample(), "unknown")
        self.source()
        self.assertEqual(self.event("sample", generation=1, seq=99, shot=0), "stale_source")
        self.sample()
        self.assertEqual(self.event("sample", generation=2, seq=1, shot=0), "unknown")
        self.assertEqual(self.step(), "gate_unknown")
        self.assertEqual(self.model.publications, 0)

    def test_l03_debounce_latest_and_edit_during_transaction(self):
        self.start()
        self.edit()
        self.event("menu", advance=1499)
        self.edit(LATEST)
        self.source()
        self.sample(advance=1499)
        self.assertEqual(self.step(), "waiting")
        self.sample(advance=1)
        self.step()
        self.assertEqual(self.session.transaction.request.snapshot, LATEST)
        self.edit()
        for _ in range(4):
            self.step()
        self.publish()
        self.step()
        self.step()
        self.assertEqual(self.ack(), "saved")
        self.assertEqual(self.session.saved, LATEST)
        self.assertEqual(self.session.current, NEW)
        self.assertEqual(self.model.save_status, "pending")
        self.assertEqual(self.ack(), "stale_save_ack")

    def test_l04_l05_display_ack_reentry_cancel_and_off(self):
        self.start()
        self.event("menu")
        self.event("draft", values=[0, 0])
        self.event("cancel")
        self.assertEqual(self.session.current, OLD)
        self.assertIsNone(self.session.due)
        self.edit()
        due = self.session.due
        self.assertEqual(self.edit(), "unchanged")
        self.assertEqual(self.session.due, due)
        for backend in ("lcd", "evf", "playback"):
            self.event("display_backend", backend=backend, generation=10, available=True)
            ack = dict(backend=backend, generation=10, revision=1,
                       mode=2 if backend == "lcd" else 0)
            self.assertIsNone(self.model.displays[backend].actual)
            self.assertEqual(self.event("display_ack", observed=False, **ack), "display_unconfirmed")
            self.assertEqual(self.event("display_ack", observed=True, **ack), "display_confirmed")
        self.event("display_backend", backend="lcd", generation=11, available=False)
        self.assertIsNone(self.model.displays["lcd"].actual)
        self.assertEqual(self.model.displays["evf"].actual, 0)
        self.assertFalse(self.session.asleep)
        self.edit(DEFAULT)
        self.assertEqual(self.event("display_ack", observed=True, **ack), "stale_display_ack")
        self.event("display_ack", backend="evf", generation=10, revision=2, mode=0, observed=True)
        self.assertEqual(self.model.displays["evf"].actual, 0)
        self.assertEqual(self.model.publications, 0)

    def test_l06_sleep_freezes_steps_and_wake_requires_revalidation(self):
        self.start()
        self.staged()
        self.event("sleep")
        self.assertEqual(self.step(advance=5000), "asleep")
        self.assertEqual(self.event("read"), "asleep")
        self.event("wake")
        self.assertEqual(self.step(), "wake_pending")
        args = dict(slot=1, volume="A", mount=1, session_ok=True)
        self.assertEqual(self.event("revalidate", backends_ok=False, **args), "wake_pending")
        self.assertEqual(self.event("revalidate", backends_ok=True, **args), "awake")
        self.assertEqual(self.step(), "gate_unknown")
        self.source()
        self.sample()
        self.assertEqual(self.step(), "publish_recheck")
        self.publish()

    def test_l06_sleep_ignores_old_published_receipt(self):
        self.start()
        self.staged()
        self.publish()
        self.step()
        self.step()
        self.event("sleep")
        self.assertEqual(self.ack(), "asleep")
        self.event("wake")
        self.event("revalidate", session_ok=True, backends_ok=True, slot=1, volume="A", mount=1)
        self.assertEqual(self.ack(), "stale_save_ack")
        self.assertEqual(self.model.save_status, "unknown")

    def test_l07_exit_before_publish_and_cold_boot_manual_read(self):
        self.start()
        self.staged()
        old_epoch = self.model.epoch
        self.event("exit")
        self.assertEqual(self.event("restored", observed=True), "confirmed")
        self.event("restored", backend="lcd", observed=True)
        self.event("restored", backend="evf", observed=False)
        self.assertEqual(self.model.display_restored, {"lcd": True, "evf": False, "playback": None})
        self.assertEqual(self.step(), "stock")
        self.event("cold")
        self.assertEqual(self.step(), "stock")
        self.assertIsNone(self.session)
        self.event("enable", slot=1)
        self.assertEqual(self.session.current, OLD)
        self.assertEqual(self.ack(epoch=old_epoch), "stale_session")
        self.assertTrue(all(d.actual is None and d.requested is None
                            for d in self.model.displays.values()))

    def test_l07_exit_after_publish_keeps_unknown_until_new_session_read(self):
        self.start()
        self.staged()
        self.publish()
        self.event("exit")
        self.assertEqual(self.model.save_status, "unknown")
        self.assertEqual(self.ack(), "stock")
        self.event("cold")
        self.event("enable", slot=1)
        self.assertEqual(self.session.current, NEW)
        self.assertIsNone(self.session.due)

    def test_l08_delay_readonly_dual_slot_and_user_conflict_choice(self):
        self.card(slot=2, volume="B", formal=encode(LATEST).hex())
        self.card(ready=False)
        self.event("enable", slot=1)
        self.edit()
        self.card(writable=False, formal=encode(OLD).hex())
        self.event("read")
        self.assertEqual(self.model.save_status, "conflict")
        self.assertEqual(self.session.current, NEW)
        self.event("resolve", keep_current=True)
        self.assertEqual(self.event("replace"), "scheduled")
        self.source()
        self.sample(advance=1500)
        self.assertEqual(self.step(), "failed")
        self.assertEqual(self.session.saved, OLD)
        self.assertEqual(self.session.failure, "read-only card")
        self.event("select", slot=2)
        self.assertEqual(self.model.save_status, "conflict")
        self.event("resolve", keep_current=False)
        self.assertEqual(self.session.current, LATEST)
        self.assertIsNone(self.session.due)
        self.assertEqual(self.model.cards[1].formal, encode(OLD))

    def test_l08_identity_loss_even_if_same_mount_tuple_returns(self):
        self.start()
        self.staged()
        self.event("sleep")
        self.card(volume=None)
        self.card(formal=encode(LATEST).hex())
        self.event("wake")
        self.event("revalidate", session_ok=True, backends_ok=True, slot=1, volume="A", mount=1)
        self.assertTrue(self.session.frozen)
        self.assertIsNone(self.session.transaction)
        self.assertIsNone(self.session.due)
        self.assertEqual(self.event("retry"), "blocked")
        self.event("select", slot=1)
        self.assertEqual(self.model.save_status, "conflict")

    def test_l08_observed_swap_cancels_even_reused_identity(self):
        self.start()
        self.staged()
        self.card(replace=True, formal=encode(LATEST).hex())
        self.assertTrue(self.session.frozen)
        self.assertEqual(self.step(), "failed")
        self.assertEqual(self.model.cards[1].formal, encode(LATEST))

    def test_l08_full_short_write_and_sync_failures_preserve_last_ack(self):
        for fault, steps, full in (("card full", 1, True), ("short write", 1, False),
                                   ("sync failed", 2, False), ("close failed", 3, False)):
            with self.subTest(fault=fault):
                self.setUp()
                self.start(full=full)
                self.edit()
                self.source()
                self.sample(advance=1500)
                for _ in range(steps):
                    self.step()
                self.assertEqual(self.step(fault=None if full else fault), "failed")
                self.assertEqual(self.session.failure, fault)
                self.assertEqual(self.session.saved, OLD)
                self.assertEqual(self.session.current, NEW)
                self.assertEqual(self.model.cards[1].formal, encode(OLD))
                self.card()
                self.assertEqual(self.step(), "failed")
                self.assertEqual(self.event("retry"), "scheduled")
                self.assertEqual(self.step(), "waiting")

    def test_l08_post_publish_faults_require_same_card_check_and_retry(self):
        for advance_metadata in (False, True):
            with self.subTest(readback=advance_metadata):
                self.setUp()
                self.start()
                self.staged()
                self.publish()
                if advance_metadata:
                    self.step()
                self.assertEqual(self.step(fault="I/O error"), "unknown_commit")
                self.assertEqual(self.session.saved, OLD)
                self.assertEqual(self.ack(), "stale_save_ack")
                self.card(read_error=True)
                self.assertEqual(self.event("retry"), "blocked")
                self.card()
                self.assertEqual(self.event("retry"), "scheduled")
                self.assertEqual(self.step(), "waiting")

    def test_l08_damaged_requires_authorization_and_unknown_version_is_read_only(self):
        for record, expected in ((b"X", "DAMAGED"),
                                 (b"A7CF\x03" + encode(OLD)[5:], "UNSUPPORTED")):
            with self.subTest(status=expected):
                self.setUp()
                self.card(formal=record.hex())
                self.event("enable", slot=1)
                self.assertEqual(self.session.current, DEFAULT)
                self.assertEqual(self.session.read_status.name, expected)
                self.assertIsNone(self.session.due)
                self.edit()
                self.source()
                self.sample(advance=1500)
                self.step()
                self.assertIsNone(self.session.transaction)
                if expected == "DAMAGED":
                    self.assertEqual(self.event("replace"), "scheduled")
                else:
                    self.assertEqual(self.event("replace"), "blocked")
                self.assertEqual(self.model.cards[1].formal, record)

    def test_l09_notice_with_replay_labels_and_truncation(self):
        self.start()
        self.edit()
        self.source()
        self.sample(Signal.EXPOSURE | Signal.CARD_ACTIVE)
        self.event("notice", power="battery", ambient_c=22, warning="heat")
        notice_seq = self.run.sequence
        self.assertEqual(self.step(), "gate_busy")
        labels = {notice_seq: {"activity": "busy", "end_advised": True},
                  self.run.sequence: {"outcome": "gate_busy", "publications": 0}}
        trace = self.run.export()
        audit = replay(trace, labels, required=labels)
        self.assertEqual(audit.verdict, Verdict.PASS)
        self.assertEqual(audit.model.snapshot(), self.model.snapshot())
        self.assertEqual(replay(trace).verdict, Verdict.UNCONFIRMED)
        self.assertEqual(replay(trace, labels, required=[99]).verdict, Verdict.UNCONFIRMED)
        self.assertEqual(replay(trace[:-5], labels).verdict, Verdict.UNCONFIRMED)
        self.assertEqual(replay(trace, {notice_seq: {"activity": "idle"}}).verdict, Verdict.FAIL)

    def test_successful_transaction_replay_and_cross_epoch_receipt(self):
        self.start()
        self.staged()
        self.publish()
        published = self.run.sequence
        self.step()
        self.step()
        old_epoch = self.model.epoch
        self.event("exit")
        self.event("enable", slot=1)
        self.staged(LATEST)
        self.publish()
        self.step()
        self.step()
        self.assertEqual(self.ack(epoch=old_epoch), "stale_session")
        stale = self.run.sequence
        self.assertEqual(self.ack(), "saved")
        labels = {
            published: {"save": "unknown", "publications": 1},
            stale: {"outcome": "stale_session", "save": "unknown"},
            self.run.sequence: {"outcome": "saved", "save": "saved", "publications": 2},
        }
        audit = replay(self.run.export(), labels, required=labels)
        self.assertEqual(audit.verdict, Verdict.PASS)
        self.assertEqual(audit.model.cards[1].formal, encode(LATEST))

    def test_l08_mount_change_in_other_slot_does_not_affect_binding(self):
        self.start()
        self.staged()
        self.card(slot=2, volume="B", mount=2)
        self.assertFalse(self.session.frozen)
        self.card(mount=2)
        self.assertTrue(self.session.frozen)
        self.assertEqual(self.step(), "failed")
        self.assertEqual(self.model.publications, 0)

    def test_bounded_trace_loss_never_passes(self):
        run = Run(capacity=2)
        for _ in range(3):
            run.event("notice", power="external", ambient_c=25)
        self.assertEqual(len(run.records), 2)
        self.assertEqual(replay(run.export(), {3: {"end_advised": False}}).verdict,
                         Verdict.UNCONFIRMED)


if __name__ == "__main__":
    unittest.main()
