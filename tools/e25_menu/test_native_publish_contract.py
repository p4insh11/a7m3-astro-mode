"""Host-only publication specification. No firmware ABI or callback implementation."""

from dataclasses import dataclass, replace
from pathlib import Path
import importlib.util
import os
import subprocess
import struct
import unittest


STOCK = tuple(range(1, 7))
ASTRO = 7
STOCK_NORMAL_ICON = 0x020CC117
STOCK_SELECTED_ICON = 0x020CC12F
ICON_W, ICON_H, ICON_STRIDE = 91, 66, 96
ICON_FRAME_BYTES = ICON_STRIDE * ICON_H * 2


@dataclass(frozen=True)
class View:
    root: tuple = STOCK
    borrowed_root: tuple = STOCK
    focus: tuple = (6, 1, 1)
    slots: tuple = ("stock event", "stock render")
    text: tuple = ("stock labels", "stock icon")


@dataclass(frozen=True)
class Request:
    revision: int
    astro: bool
    bulb_test: bool

    @property
    def lcd_ui(self):
        return "MED" if self.astro else "stock"


class Session:
    def __init__(self):
        self.stock = self.view = View()
        self.generation = 0
        self.accepting = False
        self.readers = 0
        self.confirmed = {"astro": False, "bulb_test": False}
        self.revision = 0
        self.applied = Request(0, False, False)
        self.inflight = None
        self.failed = False
        self.saved = []

    def publish(self, fail_after=None):
        assert not self.readers and not self.accepting and self.view == self.stock
        extended = STOCK + (ASTRO,)
        stages = (
            {"slots": ("extension event", "extension render")},
            {"root": extended},
            {"borrowed_root": extended},
            {"focus": (ASTRO, 1, 1), "text": ("astro labels", "astro icon")},
        )
        for index, fields in enumerate(stages):
            self.view = replace(self.view, **fields)
            if index == fail_after:
                self.revoke()
                return False
        self.generation += 1
        self.accepting = True
        return True

    def commit(self, generation, field, value):
        if not self.accepting or generation != self.generation or self.failed:
            return False
        if field not in self.confirmed or type(value) is not bool:
            return False
        if self.confirmed[field] != value:
            self.confirmed[field] = value
            self.revision += 1
        return True

    def dispatch(self):
        if self.failed or self.inflight or self.applied.revision == self.revision:
            return None
        self.inflight = Request(self.revision, **self.confirmed)
        return self.inflight

    def complete(self, verified_request, ok):
        if self.inflight is None or verified_request != self.inflight:
            return False
        self.inflight = None
        if ok:
            self.applied = verified_request
        else:
            self.failed = True
        return ok

    def save_stock_focus(self, index):
        # This projects the original cursor, never the extension's view index.
        self.saved.append(index if index in STOCK else self.stock.focus[0])

    def revoke(self):
        self.accepting = False
        if self.readers:
            return False
        self.view = self.stock
        return True


def save_guard(clamp_cat, cat, prev, cond, astro, last_cat):
    """Mirror the C helper: clamp extension category numbers and clear the
    conditional-save byte only in an ASTRO context."""
    changed = 0
    clear_cond = astro or cat > 6 or prev > 6
    if last_cat < 1 or last_cat > 6:
        last_cat = 6
    if clamp_cat and cat > 6:
        cat = last_cat
        changed |= 1
    if prev > 6:
        prev = last_cat
        changed |= 2
    if clear_cond and cond:
        cond = 0
        changed |= 4
    return changed, cat, prev, cond


def load_icon_generator():
    here = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location(
        "e25_make_icon_texture", here / "make_icon_texture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class IconModel:
    """Host mirror of the blob + .text.e25icon helper contract."""
    def __init__(self, ops=True, fail_states=()):
        self.ops = ops
        self.fail_states = set(fail_states)
        self.ready = set()
        self.failed = set()
        self.ids = {}
        self.seen = set()
        self.create = 0
        self.fail = 0
        self.release = 0
        self.next_id = 0x10000000

    def paint_want(self, state):
        stock = STOCK_SELECTED_ICON if state else STOCK_NORMAL_ICON
        if not self.ops:
            return stock
        if state in self.ready:
            return self.ids[state]
        if state in self.failed:
            return stock
        if state in self.fail_states:
            self.failed.add(state)
            self.fail += 1
            return stock
        self.next_id += 0x10
        self.ids[state] = self.next_id
        self.ready.add(state)
        self.seen.add(state)
        self.create += 1
        return self.ids[state]

    def restore(self):
        if not self.ops:
            return
        for state in (0, 1):
            if state in self.ready:
                self.ready.remove(state)
                self.release += 1
        self.failed.clear()

    @property
    def complete(self):
        return (self.ops and self.seen == {0, 1} and self.fail == 0
                and self.create >= 2 and self.release >= 2
                and not self.ready and not self.failed)


class NativePublicationContract(unittest.TestCase):
    def test_publication_failure_restores_every_stock_reference(self):
        for stage in range(4):
            with self.subTest(stage=stage):
                session = Session()
                self.assertFalse(session.publish(fail_after=stage))
                self.assertEqual(session.view, View())
                self.assertFalse(session.accepting)
                self.assertEqual(session.saved, [])

    def test_commit_is_ram_only_generation_scoped_and_idempotent(self):
        session = Session()
        self.assertTrue(session.publish())
        self.assertEqual(session.view.root[:6], STOCK)
        self.assertEqual(session.view.borrowed_root, session.view.root)
        self.assertTrue(session.commit(1, "astro", True))
        self.assertTrue(session.commit(1, "astro", True))
        self.assertTrue(session.commit(1, "bulb_test", True))
        self.assertFalse(session.commit(1, "stock_setting", True))
        self.assertFalse(session.commit(1, "astro", 2))
        self.assertEqual(session.revision, 2)
        self.assertEqual(session.saved, [])
        session.save_stock_focus(ASTRO)
        session.save_stock_focus(4)
        self.assertEqual(session.saved, [6, 4])
        self.assertTrue(session.revoke())
        self.assertTrue(session.publish())
        self.assertFalse(session.commit(1, "astro", False))
        self.assertTrue(session.confirmed["astro"])

    def test_freeze_before_waiting_for_last_reader_then_restore(self):
        session = Session()
        session.publish()
        session.readers = 1
        self.assertFalse(session.revoke())
        self.assertEqual(session.view.root[-1], ASTRO)
        self.assertFalse(session.commit(1, "astro", True))
        session.readers = 0
        self.assertTrue(session.revoke())
        self.assertTrue(session.revoke())
        self.assertEqual(session.view, View())


    def test_two_options_dispatch_serially_with_fixed_med(self):
        session = Session()
        session.publish()
        self.assertTrue(session.commit(1, "astro", True))
        first = session.dispatch()
        self.assertEqual(first, Request(1, True, False))
        self.assertEqual(first.lcd_ui, "MED")
        self.assertTrue(session.commit(1, "bulb_test", True))
        self.assertIsNone(session.dispatch())
        self.assertFalse(session.complete(Request(1, False, False), True))
        self.assertTrue(session.complete(first, True))

        self.assertTrue(session.revoke())
        self.assertTrue(session.publish())
        self.assertFalse(session.commit(1, "astro", False))
        self.assertTrue(session.commit(2, "astro", False))
        off = session.dispatch()
        self.assertEqual(off, Request(3, False, True))
        self.assertEqual(off.lcd_ui, "stock")
        self.assertTrue(session.complete(off, True))
        self.assertFalse(session.complete(first, True))
        self.assertEqual(session.saved, [])

    def test_failed_off_does_not_acknowledge_restoration(self):
        session = Session()
        session.publish()
        session.commit(1, "astro", True)
        on = session.dispatch()
        self.assertTrue(session.complete(on, True))
        session.commit(1, "astro", False)
        self.assertFalse(session.complete(session.dispatch(), False))
        self.assertEqual(session.applied, on)
        self.assertTrue(session.failed)
        self.assertFalse(session.commit(1, "bulb_test", True))
        self.assertIsNone(session.dispatch())

    def test_two_extension_ids_and_fixed_med_mapping(self):
        astro_id, bulb_id = 0x7f01, 0x7f02
        self.assertGreater(astro_id, 0x269)
        self.assertGreater(bulb_id, 0x269)
        self.assertNotEqual(astro_id, bulb_id)
        self.assertEqual({astro_id, bulb_id}, {0x7f01, 0x7f02})
        session = Session()
        self.assertTrue(session.publish())
        self.assertTrue(session.commit(1, "astro", True))
        request = session.dispatch()
        self.assertEqual(request.lcd_ui, "MED")
        self.assertFalse(request.bulb_test)
        self.assertFalse(session.commit(1, "unknown_id", True))

    def test_save_guard_preserves_stock_and_clamps_astro(self):
        self.assertEqual(save_guard(0, 4, 2, 1, False, 6), (0, 4, 2, 1))
        self.assertEqual(save_guard(1, 7, 5, 1, True, 6), (5, 6, 5, 0))
        self.assertEqual(save_guard(1, 6, 7, 1, True, 4), (6, 6, 4, 0))
        self.assertEqual(save_guard(0, 7, 7, 1, True, 5), (6, 7, 5, 0))
        self.assertEqual(save_guard(1, 5, 2, 1, False, 6), (0, 5, 2, 1))
        self.assertEqual(save_guard(1, 7, 0, 1, True, 0)[0:2], (5, 6))
        self.assertEqual(save_guard(1, 7, 5, 1, False, 6), (5, 6, 5, 0))
        self.assertEqual(save_guard(1, 6, 7, 1, False, 4), (6, 6, 4, 0))


class IconTextureContract(unittest.TestCase):
    def test_icon_texture_binary_matches_design_sources(self):
        gen = load_icon_generator()
        data = (Path(__file__).resolve().parent / "e25_astro_icon_4444.bin").read_bytes()
        self.assertEqual(len(data), ICON_FRAME_BYTES * 2)
        self.assertEqual(data, gen.build_texture())

    def test_icon_texture_padding_quantization_and_digests(self):
        gen = load_icon_generator()
        normal, selected = gen.read_sources()
        data = (Path(__file__).resolve().parent / "e25_astro_icon_4444.bin").read_bytes()
        for state, (rows, rgb) in enumerate(((normal, 160), (selected, 255))):
            frame = data[state * ICON_FRAME_BYTES:(state + 1) * ICON_FRAME_BYTES]
            words = struct.unpack("<%dH" % (ICON_STRIDE * ICON_H), frame)
            rgb4 = gen.quant4(rgb)
            self.assertEqual(words[0],
                             (rgb4 << 12) | (rgb4 << 8) | (rgb4 << 4)
                             | gen.quant4(rows[0][0][3]))
            digest = 2166136261
            for y in range(ICON_H):
                for x in range(ICON_STRIDE):
                    word = words[y * ICON_STRIDE + x]
                    if x >= ICON_W:
                        self.assertEqual(word, 0)
                        continue
                    a4 = gen.quant4(rows[y][x][3])
                    self.assertEqual(word, (rgb4 << 12) | (rgb4 << 8) | (rgb4 << 4) | a4)
                    digest = ((digest ^ (word & 255)) * 16777619) & 0xFFFFFFFF
                    digest = ((digest ^ (word >> 8)) * 16777619) & 0xFFFFFFFF
            expected = 0x34ECFE96 if state == 0 else 0xC9C44CE6
            self.assertEqual(digest, expected)

    def test_icon_helper_falls_back_to_stock_and_releases(self):
        plain = IconModel(ops=False)
        self.assertEqual(plain.paint_want(0), STOCK_NORMAL_ICON)
        self.assertEqual(plain.paint_want(1), STOCK_SELECTED_ICON)
        plain.restore()
        self.assertFalse(plain.complete)

        model = IconModel(fail_states=(1,))
        self.assertNotEqual(model.paint_want(0), STOCK_NORMAL_ICON)
        self.assertEqual(model.paint_want(1), STOCK_SELECTED_ICON)
        self.assertEqual(model.fail, 1)
        self.assertEqual(model.seen, {0})
        self.assertEqual(model.release, 0)
        model.restore()
        self.assertEqual(model.ready, set())
        self.assertEqual(model.failed, set())
        self.assertEqual(model.release, 1)
        self.assertFalse(model.complete)

    def test_icon_helper_retries_after_release_and_requires_both_states(self):
        model = IconModel(fail_states=(1,))
        first_normal = model.paint_want(0)
        self.assertEqual(model.paint_want(1), STOCK_SELECTED_ICON)
        self.assertEqual(model.paint_want(1), STOCK_SELECTED_ICON)
        self.assertEqual(model.fail, 1)
        model.restore()
        self.assertEqual(model.release, 1)
        model.fail_states.clear()
        second_normal = model.paint_want(0)
        second_selected = model.paint_want(1)
        self.assertNotEqual(second_normal, first_normal)
        self.assertNotEqual(second_selected, STOCK_SELECTED_ICON)
        self.assertEqual(model.fail, 1)
        self.assertEqual(model.seen, {0, 1})
        model.restore()
        self.assertEqual(model.release, 3)
        self.assertFalse(model.complete)  # fail counter is sticky for the run

        clean = IconModel()
        self.assertNotEqual(clean.paint_want(0), STOCK_NORMAL_ICON)
        self.assertNotEqual(clean.paint_want(1), STOCK_SELECTED_ICON)
        clean.restore()
        self.assertTrue(clean.complete)



class AdaptiveRootContract(unittest.TestCase):
    def test_wait_is_bounded_and_precedes_target_install(self):
        source = Path(__file__).with_name("installer.c").read_text()
        main = source[source.index("int main("):]
        self.assertLess(main.index("wait_root(start)"), main.index("install()"))
        self.assertIn("now-start>=45u", source)
        self.assertIn("now-start>=150", main)

    def test_dynamic_table_is_rechecked_and_restored(self):
        installer = Path(__file__).with_name("installer.c").read_text()
        preview = Path(__file__).with_name("preview.c").read_text()
        self.assertIn("mapped_node_data(r[1],24,0)", installer)
        self.assertIn("same(kids,kids_again,24)", installer)
        main = installer[installer.index("int main("):]
        self.assertLess(main.index("discover_root(live_root"), main.index("assets()"))
        self.assertIn('return "TABLE_MAP"', installer)
        self.assertIn('return "UNSTABLE"', installer)
        self.assertIn("if(table_read)for", installer)
        helper = Path(__file__).with_name("icon_code.c").read_text()
        self.assertLess(helper.index("if(!e25_root_owned"), helper.index("r[6]=nv->root_publish_selection"))
        self.assertIn("live_root[1]!=root_snapshot[1]", installer)
        self.assertIn("r[1]=nv->stock_children", helper)
        self.assertIn("r[6]=nv->root_publish_selection", helper)


    def test_render_rechecks_root_after_first_publish(self):
        source = Path(__file__).with_name("preview.c").read_text()
        render = source[source.index("void e25_render("):]
        self.assertLess(render.index("root_pub_ok(p,nv)"), render.index("E25_NF_PUBLISH_PEND"))
        self.assertIn("nv->verify_fail++", render)
        self.assertIn("if(restore_root_stock(p,nv))", render)

    def test_tab_rect_is_verified_before_install_and_used_after_render(self):
        installer = Path(__file__).with_name("installer.c").read_text()
        main = installer[installer.index("int main("):]
        self.assertLess(main.index("discover_tab_rect()"), main.index("assets()"))
        self.assertIn("0x790db4u", installer)
        self.assertIn("0x790e34u", installer)
        self.assertIn("tab_rect[0]=(short)(previous[0]+86)", installer)
        preview = Path(__file__).with_name("preview.c").read_text()
        self.assertIn("r[i]=nv->icon_rect[i]", preview)
        self.assertIn("place(w,icon,r,1)", preview)
        self.assertIn("place(w,icon,r,0)", preview)


    def test_publish_checks_live_children_before_installing_manager(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        publish = preview[preview.index("if(!(nv->flags&E25_NF_PUBLISHED)){"):]
        self.assertLess(publish.index("E25_ERR_CHILD_CHANGED"), publish.index("W(mgr,0)=fake"))
        helper = Path(__file__).with_name("icon_code.c").read_text()
        self.assertIn("if(table[i]!=nv->top[i])return 0", helper)
        self.assertIn("node[0]!=p->cc+0x918ec8u||node[4]!=p->root", helper)

    def test_widget_replacement_retains_recovery_state(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        pre = preview[preview.index("int e25_render_pre("):]
        self.assertLess(pre.index("if(m->err&E25_ERR_OWNER_CHANGED)"), pre.index("nv->widget=(u32)w"))
        self.assertNotIn("nv->widget=0;nv->label_mask=0;nv->icon_saved=0", preview)
        self.assertIn("nv->widget&&!replaced", preview)
        installer = Path(__file__).with_name("installer.c").read_text()
        self.assertIn('note("E25_WIDGET_RESTORE_UNCONFIRMED")', installer)
        self.assertIn("restore_fail=!!(mf.err&E25_ERR_OWNER_CHANGED)", installer)


    def test_replaced_owner_events_still_guard_save_without_reading_topbar(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        event = preview[preview.index("u32 e25_event("):preview.index("void e25_close_pre(")]
        self.assertIn("int entering=!(m->err&E25_ERR_OWNER_CHANGED)&&", event)
        self.assertLess(event.index("view_ok(self,p)"), event.index("guard_apply(self,nv,0,astro)"))
        self.assertIn("guard_apply(self,nv,1,a15)", event)

    def test_verified_replacement_close_releases_owned_resources(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        close = preview[preview.index("void e25_close_pre("):preview.index("int e25_render_pre(")]
        self.assertLess(close.index("view_ok(self,p)"), close.index("if(current||replaced)"))
        self.assertIn("if(nv->widget&&!replaced)", close)
        self.assertIn("if(m->request||replaced)", close)
        self.assertLess(close.index("restore_root_stock(p,nv)"), close.index("E25_NF_CLEANED"))
        installer = Path(__file__).with_name("installer.c").read_text()
        self.assertIn("!(errors&E25_ERR_OWNER_CHANGED)", installer)


class LinkedPayloadContract(unittest.TestCase):
    def test_linked_payload_matches_installer_bounds(self):
        tools = Path(__file__).resolve().parent
        elf = Path(os.environ.get("E25_TEST_ELF", tools.parents[1] / "tests/e25_menu/e25_preview.elf"))
        readelf = os.environ.get("ARM_READELF", "/opt/homebrew/opt/llvm/bin/llvm-readelf")
        rows = subprocess.check_output([readelf, "-sW", elf], text=True).splitlines()
        symbols = {row.split()[-1]: int(row.split()[1], 16)
                   for row in rows if row.split() and row.split()[-1].startswith("e25_")}
        blob = symbols["e25_blob_start"]
        end = symbols["e25_blob_end"]
        params = symbols["e25_blob_params"]
        params_end = symbols["e25_blob_params_end"]
        self.assertTrue(0 < end - blob <= 4096)
        self.assertTrue(blob <= params < params_end <= end)
        self.assertEqual((params - blob) % 4, 0)
        self.assertEqual(params_end - params, 56)
        code = symbols["e25_icon_code_start"]
        code_size = symbols["e25_icon_code_end"] - code
        self.assertTrue(0 < code_size <= 4096)
        helper = symbols["e25_icon_helper"] - code
        self.assertEqual(helper & 1, 1)
        self.assertTrue(0 <= (helper & ~1) < code_size)
        texture = symbols["e25_icon_tex_end"] - symbols["e25_icon_tex_start"]
        self.assertEqual(texture, 2 * ICON_FRAME_BYTES)
        self.assertLessEqual(texture, 7 * 4096)
        source = (tools / "installer.c").read_text()
        self.assertIn("it!=E25_ICON_TEX_TOTAL_BYTES", source)
        self.assertNotIn("it!=E25_ICON_TEX_BYTES", source)


class FreezeHardeningContract(unittest.TestCase):
    def test_discovery_returns_before_writes_and_smoke_skips_backend(self):
        source = Path(__file__).with_name("installer.c").read_text()
        main = source[source.index("int main("):]
        self.assertIn("fd=open(MEM,discover_only?0:2)", source)
        self.assertLess(main.index("E25_DISC_ONLY_DONE"), main.index("assets()"))
        self.assertIn("if(!smoke&&!error&&m.seq!=seen", main)
        self.assertIn("E25_WD_PHASE_TIMEOUT", main)

    def test_callbacks_try_once_and_render_uses_stock_icon(self):
        source = Path(__file__).with_name("preview.c").read_text()
        lock = source[source.index("static LOCAL int lock("):source.index("static LOCAL void unlock(")]
        self.assertNotIn("for(", lock)
        self.assertEqual(lock.count("__atomic_compare_exchange_n"), 1)
        paint = source[source.index("static LOCAL int paint_icon("):source.index("static LOCAL int restore_icon(")]
        self.assertNotIn("nv->icon_ops", paint)


    def test_smoke_success_requires_clean_host_and_icon_restore(self):
        source = Path(__file__).with_name("installer.c").read_text()
        branch = source[source.index("if(smoke&&native_ok)"):source.index('note("E25_SMOKE_STOCK_RESTORED")')]
        for check in ("!error", "!mf.err", "mf.icon_restore", "!nv.icon_saved", "mf.restore_mask&0x20u"):
            self.assertIn(check, branch)
        self.assertIn('note("E25_SMOKE_INCOMPLETE_RESOURCES_RESTORED")', source)

    def test_attach_timeout_reports_failed_detach(self):
        source = Path(__file__).with_name("installer.c").read_text()
        wait = source[source.index('note("E25_WD_ATTACH_WAIT")'):source.index("if(s!=19)")]
        self.assertIn('if(!tr(DETACH,0))note("E25_WD_ATTACH_DETACH_UNCONFIRMED")', wait)


if __name__ == "__main__":
    unittest.main()
