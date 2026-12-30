"""Host-only C/Python comparisons with explicit assertions for known differences."""
import contextlib
import importlib.util
import io
from pathlib import Path
import unittest

from parity_fakes import DisplayBackend, Installer, Marker
from test_display_contract import Display, display_state
from test_integration_contract import Controller, Settings
from test_lifecycle import Model


def edit(c, field, delta, confirm=None):
    generation = c.generation
    c.begin(generation, field)
    c.move(generation, delta)
    (confirm or c.confirm)(generation)


class ReentryTests(unittest.TestCase):
    def test_pending_confirmation_and_ack_numbers_across_reentry(self):
        c = Controller()
        mode1 = Settings(mode=1)
        mode1_high = Settings(mode=1, brightness=1)

        def state(draft, revision, inflight, applied_revision, confirmed, applied):
            self.assertEqual(
                (c.draft, c.revision, c.inflight, c.applied_revision, c.confirmed, c.applied),
                (draft, revision, inflight, applied_revision, confirmed, applied),
            )

        c.open(1)
        edit(c, "mode", 1)
        state(None, 1, None, 0, mode1, Settings())
        c.close(1)
        c.open(2)
        c.begin(2, "mode")
        state(("mode", 1), 1, None, 0, mode1, Settings())
        c.confirm(2)
        state(None, 1, None, 0, mode1, Settings())
        self.assertFalse(c.complete(1, mode1, True))
        c.close(2)
        first = c.dispatch()
        self.assertEqual(first, (1, mode1))
        state(None, 1, first, 0, mode1, Settings())
        c.open(3)
        edit(c, "brightness", 1)
        state(None, 2, first, 0, mode1_high, Settings())
        # 差异断言：C 忙时返回 0，Controller 返回已有在途元组。
        self.assertIs(c.dispatch(), first)
        for invalid in (0, 2):
            self.assertFalse(c.complete(invalid, mode1, True))
            state(None, 2, first, 0, mode1_high, Settings())
        self.assertTrue(c.complete(*first, True))
        state(None, 2, None, 1, mode1_high, mode1)
        second = c.dispatch()
        self.assertEqual(second, (2, mode1_high))
        self.assertFalse(c.complete(*first, True))
        state(None, 2, second, 1, mode1_high, mode1)
        self.assertTrue(c.complete(*second, True))
        self.assertFalse(c.complete(*second, True))
        state(None, 2, None, 2, mode1_high, mode1_high)

    def test_difference_no_owner_before_and_after_close(self):
        for opened_then_closed in (False, True):
            with self.subTest(opened_then_closed=opened_then_closed):
                c = Controller()
                if opened_then_closed:
                    c.open(1)
                    c.begin(1, "bulb_dry")
                    c.move(1, 1)
                    c.close(1)
                self.assertEqual((c.owner, c.draft), (None, None))
                c.begin(0, "mode")
                c.move(0, 1)
                c.confirm(0)
                self.assertEqual((c.draft, c.revision), (None, 0))
                # 差异断言：C 的无 owner 哨兵 0 被拒绝，Python 的 None 可编辑。
                c.begin(None, "mode")
                self.assertEqual(c.draft, ("mode", 0))
                c.move(None, 1)
                self.assertEqual(c.draft, ("mode", 1))
                c.confirm(None)
                self.assertEqual((c.draft, c.revision, c.confirmed), (None, 1, Settings(mode=1)))

    def test_difference_scalar_ack_scope(self):
        c = Controller()
        c.open(1)
        edit(c, "mode", 1)
        first = c.dispatch()
        edit(c, "mode", 1)
        model = Model(desired=2, revision=2)
        model.backend_ack(1, 1, True)
        self.assertEqual(model.applied_revision, 0)
        self.assertTrue(c.complete(*first, True))
        self.assertEqual(c.applied_revision, 1)
        latest = c.dispatch()
        self.assertFalse(c.complete(*latest, False))
        self.assertFalse(c.complete(*latest, True))
        # 差异断言：标量模型只看最新目标，失败后仍可直接接受成功。
        model.backend_ack(2, 2, False)
        self.assertEqual(model.applied_revision, 0)
        model.backend_ack(2, 2, True)
        self.assertEqual((model.applied, model.applied_revision), (2, 2))
        self.assertEqual((c.applied, c.applied_revision, c.failure), (Settings(mode=1), 1, True))


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.c = Controller()
        self.c.open(1)
        self.backend = DisplayBackend()

    def submit(self):
        job = self.c.dispatch()
        self.assertIsNotNone(job)
        accepted = self.backend.apply(job[1])
        self.assertEqual(self.c.complete(*job, accepted), accepted)
        return accepted

    def test_mode2_arming_and_delayed_brightness(self):
        edit(self.c, "mode", 2)
        self.assertEqual((self.c.inflight, self.c.applied_revision, self.backend.requests), (None, 0, []))
        job = self.c.dispatch()
        self.assertEqual(job, (1, Settings(mode=2)))
        self.assertEqual(self.backend.requests, [])
        self.assertTrue(self.backend.apply(job[1]))
        self.assertEqual((self.backend.requested, self.backend.verified, self.c.applied_revision), (3, 0, 0))
        self.assertTrue(self.c.complete(*job, True))
        self.assertEqual((self.c.applied_revision, self.backend.verified), (1, 0))
        self.assertEqual(self.backend.tick(), 0)
        edit(self.c, "brightness", 1)
        self.assertTrue(self.submit())
        # 差异断言：设备记账可领先物理更新；Controller 只有一次 complete。
        self.assertEqual((self.c.applied_revision, self.backend.requested, self.backend.verified), (2, 4, 3))
        self.assertEqual(self.backend.tick(), 0)
        self.assertEqual(self.backend.verified, 4)

    def test_mode2_tick_failure_preserves_ack_history(self):
        for restored in (False, True):
            with self.subTest(restored=restored):
                self.setUp()
                edit(self.c, "mode", 2)
                self.assertTrue(self.submit())
                self.assertEqual(self.backend.tick(), 0)
                edit(self.c, "brightness", 1)
                self.assertTrue(self.submit())
                self.assertEqual(self.backend.tick(update_ok=False, restore_ok=restored), 1 if restored else 2)
                self.assertEqual(self.backend.verified, 0 if restored else None)
                self.assertEqual(self.c.applied, Settings(mode=2, brightness=1))
                self.assertEqual((self.c.applied_revision, self.c.failure), (2, False))

    def test_different_nonzero_profiles_rejected(self):
        for start, field, delta in ((1, "brightness", 1), (1, "mode", 1), (2, "mode", -1)):
            with self.subTest(start=start, field=field):
                self.setUp()
                edit(self.c, "mode", start)
                self.assertTrue(self.submit())
                if start == 2:
                    self.assertEqual(self.backend.tick(), 0)
                edit(self.c, field, delta)
                self.assertFalse(self.submit())
                self.assertEqual(self.c.applied, Settings(mode=start))
                self.assertEqual((self.c.revision, self.c.applied_revision, self.c.inflight, self.c.failure),
                                 (2, 1, None, True))
                self.assertEqual(self.backend.verified, 1 if start == 1 else 3)

    def test_off_coalesced_before_dispatch_cannot_unlock_switch(self):
        for dispatch_off in (False, True):
            with self.subTest(dispatch_off=dispatch_off):
                self.setUp()
                edit(self.c, "mode", 1)
                self.assertTrue(self.submit())
                edit(self.c, "mode", -1)
                if dispatch_off:
                    self.assertTrue(self.submit())
                    self.assertEqual(self.backend.verified, 0)
                edit(self.c, "mode", 2)
                self.assertEqual(self.submit(), dispatch_off)
                self.assertEqual(self.backend.requests, [1, 0, 3] if dispatch_off else [1, 3])
                self.assertEqual(self.c.applied_revision, 3 if dispatch_off else 1)

    def test_evf_and_bulb_preference_only(self):
        edit(self.c, "mode", 1)
        self.assertTrue(self.submit())
        for revision, field in enumerate(("evf", "bulb_dry"), start=2):
            edit(self.c, field, 1)
            self.assertTrue(self.submit())
            self.assertEqual(self.c.applied_revision, revision)
            self.assertEqual(self.backend.requests, [1])
            self.assertEqual((self.backend.requested, self.backend.verified), (1, 1))
        self.assertEqual(self.c.applied, Settings(mode=1, evf=1, bulb_dry=1))


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.marker = Marker()
        self.marker.open("first")
        self.installer = Installer(self.marker)

    def pending(self):
        edit(self.marker.lc, "mode", 1, self.marker.confirm)
        self.marker.event_exit("first")
        self.assertTrue(self.installer.begin_wait())
        self.assertEqual(self.installer.seen, 1)

    def test_seq_only_changes_on_effective_confirmation(self):
        m = self.marker
        c = m.lc
        c.begin(1, "mode")
        c.move(1, 1)
        m.confirm(0)
        self.assertEqual((m.seq, c.revision, c.draft), (0, 0, ("mode", 1)))
        m.confirm(1)
        self.assertEqual((m.seq, c.revision, c.draft), (1, 1, None))
        m.confirm(1)
        edit(c, "mode", 0, m.confirm)
        self.assertEqual((m.seq, c.revision, c.draft), (1, 1, None))
        self.assertFalse(self.installer.begin_wait())
        # 差异断言：Controller 可在菜单打开时派发。
        self.assertEqual(c.dispatch(), (1, Settings(mode=1)))
        m.event_exit("first")
        m.open("second")
        c.begin(2, "brightness")
        m.event_exit("second")
        self.assertEqual((m.seq, c.revision, c.draft), (1, 1, None))

    def test_wait_window_refuses_active_reentry_or_changed_seq(self):
        for change_seq in (False, True):
            with self.subTest(change_seq=change_seq):
                self.setUp()
                self.pending()
                self.marker.open("second")
                if change_seq:
                    edit(self.marker.lc, "brightness", 1, self.marker.confirm)
                    self.marker.event_exit("second")
                self.assertEqual(self.marker.seq, 2 if change_seq else 1)
                self.assertIsNone(self.installer.reread())
                self.assertEqual(self.installer.error, 1)
                self.assertFalse(self.installer.begin_wait())
                self.assertEqual(self.installer.backend.requests, [])

    def test_wait_window_accepts_reentry_that_closed_without_confirmation(self):
        self.pending()
        self.marker.open("second")
        self.marker.event_exit("second")
        local = self.installer.reread()
        self.assertEqual((local.generation, local.revision), (2, 1))
        self.installer.apply_and_write_back(local)
        self.assertEqual((self.marker.lc.applied_revision, self.marker.seq), (1, 1))
        self.assertEqual(self.installer.status, (1, 0))
        self.assertFalse(self.installer.begin_wait())

    def test_late_confirmation_or_owner_can_be_replaced_by_whole_block(self):
        for changed in (False, True):
            with self.subTest(new_confirmation=changed):
                self.setUp()
                self.pending()
                local = self.installer.reread()
                live = self.marker.lc

                def after_apply():
                    self.marker.open("second")
                    if changed:
                        edit(live, "brightness", 1, self.marker.confirm)
                    live.begin(2, "bulb_dry")
                    live.move(2, 1)
                    self.assertEqual((live.owner, live.draft), (2, ("bulb_dry", 1)))

                self.installer.apply_and_write_back(local, before_write=after_apply)
                # 差异断言、需复核：替身按源码整块回写，marker 元数据仍是新的。
                self.assertEqual((self.marker.owner, self.marker.seq), ("second", 2 if changed else 1))
                c = self.marker.lc
                self.assertEqual((c.owner, c.generation, c.draft), (None, 1, None))
                self.assertEqual((c.revision, c.applied_revision, c.confirmed), (1, 1, Settings(mode=1)))
                self.assertEqual(live.confirmed, Settings(mode=1, brightness=int(changed)))

    def test_status_failure_occurs_after_lifecycle_write_back(self):
        self.pending()
        self.installer.apply_and_write_back(self.installer.reread(), status_ok=False)
        self.assertEqual((self.installer.error, self.installer.status), (2, None))
        self.assertEqual((self.marker.lc.applied_revision, self.marker.lc.failure), (1, False))
        self.assertEqual(self.installer.backend.verified, 1)
        self.assertFalse(self.installer.begin_wait())

    def test_render_and_event_cleanup_orders(self):
        for render_first in (False, True):
            with self.subTest(render_first=render_first):
                self.setUp()
                m = self.marker
                m.lc.begin(1, "mode")
                m.lc.move(1, 1)
                if render_first:
                    m.render_clear("first")
                    m.event_exit("first")
                    # 差异断言、需复核：render clear 只清视图，编辑代际暂留。
                    self.assertEqual((m.lc.owner, m.lc.draft), (1, ("mode", 1)))
                else:
                    m.event_exit("first")
                    m.render_clear("first")
                    self.assertEqual((m.lc.owner, m.lc.draft), (None, None))
                self.assertIsNone(m.owner)
                m.open("second")
                self.assertEqual((m.lc.owner, m.lc.draft, m.seq), (2, None, 0))
                m.render_clear("first")
                m.event_exit("first")
                m.confirm(1)
                self.assertEqual((m.owner, m.lc.owner, m.seq), ("second", 2, 0))


class DisplayParityTests(unittest.TestCase):
    def test_pending_off_and_unknown_normalization(self):
        c = Controller()
        c.open(1)
        edit(c, "mode", 1)
        edit(c, "brightness", 1)
        self.assertTrue(c.complete(*c.dispatch(), True))
        edit(c, "mode", -1)
        self.assertFalse(c.enabled("brightness"))
        self.assertFalse(c.enabled("evf"))
        self.assertEqual(display_state(c.applied, "LCD", "menu"), Display("red", "red", "HIGH"))
        self.assertFalse(c.complete(*c.dispatch(), False))
        self.assertEqual(display_state(c.applied, "LCD", "menu", known=not c.failure),
                         Display("UNKNOWN", "UNKNOWN", "UNKNOWN"))

    def test_menu_selection_draft_and_disabled_text_snapshot(self):
        spec = importlib.util.spec_from_file_location(
            "e25_demo", Path(__file__).with_name("__main__.py")
        )
        demo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        menu = demo.Menu()
        menu.key("ok")
        menu.key("+")

        def rows():
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                menu.show()
            return output.getvalue().splitlines()[1:]

        self.assertEqual(rows(), [
            "> Display M1 [draft]",
            "  Brightness MED [disabled]",
            "  EVF original [disabled]",
            "  BULB TEST OFF ",
        ])
        menu.key("ok")
        menu.key("+")
        menu.key("ok")
        menu.key("+")
        self.assertEqual(rows()[1], "> Brightness HIGH [draft]")

        # 差异断言：演示文字无截断。设备 31 字节上限由 C 行标签回归验证。
        long_label = "0123456789012345678901234567890123456789"
        demo.labels = (long_label,) + demo.labels[1:]
        self.assertEqual(rows()[0], "  0123456789012345678901234567890123456789 M1 ")


if __name__ == "__main__":
    unittest.main()
