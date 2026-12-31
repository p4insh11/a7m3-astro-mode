"""Host-only publication specification. No firmware ABI or callback implementation."""

from dataclasses import dataclass, replace
from pathlib import Path
import os
import subprocess
import tempfile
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
    bulb: bool
    lim28: bool


class Session:
    def __init__(self):
        self.stock = self.view = View()
        self.generation = 0
        self.accepting = False
        self.readers = 0
        self.confirmed = {"bulb": False, "lim28": False}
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
            {"text": ("extension titles", "stock star")},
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

    def enter_extension(self, at_topbar, direction):
        category = self.view.focus[0]
        if (self.accepting and at_topbar and ASTRO in self.view.root and
                (category, direction) in ((6, "right"), (1, "left"))):
            self.view = replace(self.view, focus=(ASTRO, 1, 1))
            return True
        return False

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
        self.assertTrue(session.commit(1, "bulb", True))
        self.assertTrue(session.commit(1, "bulb", True))
        self.assertTrue(session.commit(1, "lim28", True))
        self.assertFalse(session.commit(1, "stock_setting", True))
        self.assertFalse(session.commit(1, "bulb", 2))
        self.assertEqual(session.revision, 2)
        self.assertEqual(session.saved, [])
        session.save_stock_focus(ASTRO)
        session.save_stock_focus(4)
        self.assertEqual(session.saved, [6, 4])
        self.assertTrue(session.revoke())
        self.assertTrue(session.publish())
        self.assertFalse(session.commit(1, "bulb", False))
        self.assertTrue(session.confirmed["bulb"])

    def test_reopen_requires_topbar_navigation_each_cycle(self):
        session = Session()
        for _ in range(2):
            self.assertTrue(session.publish())
            self.assertEqual(session.view.focus[0], 6)
            self.assertFalse(session.enter_extension(False, "right"))
            self.assertTrue(session.enter_extension(True, "right"))
            self.assertEqual(session.view.focus[0], ASTRO)
            self.assertTrue(session.revoke())
            self.assertEqual(session.view, session.stock)

    def test_freeze_before_waiting_for_last_reader_then_restore(self):
        session = Session()
        session.publish()
        session.readers = 1
        self.assertFalse(session.revoke())
        self.assertEqual(session.view.root[-1], ASTRO)
        self.assertFalse(session.commit(1, "bulb", True))
        session.readers = 0
        self.assertTrue(session.revoke())
        self.assertTrue(session.revoke())
        self.assertEqual(session.view, View())


    def test_two_options_dispatch_serially(self):
        session = Session()
        session.publish()
        self.assertTrue(session.commit(1, "bulb", True))
        first = session.dispatch()
        self.assertEqual(first, Request(1, True, False))
        self.assertTrue(session.commit(1, "lim28", True))
        self.assertIsNone(session.dispatch())
        self.assertFalse(session.complete(Request(1, False, False), True))
        self.assertTrue(session.complete(first, True))

        self.assertTrue(session.revoke())
        self.assertTrue(session.publish())
        self.assertFalse(session.commit(1, "bulb", False))
        self.assertTrue(session.commit(2, "bulb", False))
        off = session.dispatch()
        self.assertEqual(off, Request(3, False, True))
        self.assertTrue(session.complete(off, True))
        self.assertFalse(session.complete(first, True))
        self.assertEqual(session.saved, [])

    def test_failed_off_does_not_acknowledge_restoration(self):
        session = Session()
        session.publish()
        session.commit(1, "bulb", True)
        on = session.dispatch()
        self.assertTrue(session.complete(on, True))
        session.commit(1, "bulb", False)
        self.assertFalse(session.complete(session.dispatch(), False))
        self.assertEqual(session.applied, on)
        self.assertTrue(session.failed)
        self.assertFalse(session.commit(1, "lim28", True))
        self.assertIsNone(session.dispatch())

    def test_two_extension_ids_and_independent_values(self):
        lim28_id, bulb_id = 0x7f03, 0x7f02
        self.assertGreater(lim28_id, 0x269)
        self.assertGreater(bulb_id, 0x269)
        self.assertNotEqual(lim28_id, bulb_id)
        self.assertEqual({lim28_id, bulb_id}, {0x7f02, 0x7f03})
        session = Session()
        self.assertTrue(session.publish())
        self.assertTrue(session.commit(1, "bulb", True))
        request = session.dispatch()
        self.assertFalse(request.lim28)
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


class AdaptiveRootContract(unittest.TestCase):
    def test_wait_is_bounded_and_precedes_target_install(self):
        source = Path(__file__).with_name("installer.c").read_text()
        main = source[source.index("int main("):]
        self.assertLess(main.index("wait_root(start)"), main.index("install(close_flags)"))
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
        helper = Path(__file__).with_name("icon_code.c").read_text()
        self.assertIn("nv->icon_rect,1", helper)
        self.assertIn("u32 icon=w+0x1840u", helper)
        for untouched in ("0x2720", "0x960", "0205c6bd", "020cc146"):
            self.assertNotIn(untouched, helper)
        self.assertIn("(nv->flags&E25_NF_STAR_SELECTED)?e25_stock_star_resource(ICON_WORD(w,0x1d4),1u):E25_STOCK_STAR", helper)
        self.assertIn("if(id==E25_STOCK_STAR_SELECTED)nv->icon_selected++", helper)
        self.assertIn("1u:nv->icon_flag", helper)
        self.assertNotIn("create_image", helper)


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
        self.assertIn("nv->widget&&!replaced&&!(nv->flags&E25_NF_DEFER_WIDGET)", preview)
        installer = Path(__file__).with_name("installer.c").read_text()
        self.assertIn('note("E25_WIDGET_RESTORE_UNCONFIRMED")', installer)
        self.assertIn("restore_fail=!!(mf.err&E25_ERR_OWNER_CHANGED)", installer)


    def test_replaced_owner_events_still_guard_save_without_reading_topbar(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        event = preview[preview.index("u32 e25_event("):preview.index("u32 e25_close_pre(")]
        self.assertIn("int entering=!(m->err&E25_ERR_OWNER_CHANGED)&&", event)
        self.assertLess(event.index("view_ok(self,p)"), event.index("guard_apply(self,nv,0,astro)"))
        self.assertIn("guard_apply(self,nv,1,a15)", event)

    def test_verified_replacement_close_releases_owned_resources(self):
        preview = Path(__file__).with_name("preview.c").read_text()
        close = preview[preview.index("u32 e25_close_pre("):preview.index("int e25_render_pre(")]
        self.assertLess(close.index("view_ok(self,p)"), close.index("if(current||replaced)"))
        self.assertIn("if(nv->widget&&!replaced&&!(nv->flags&E25_NF_DEFER_WIDGET))", close)
        self.assertIn("if((m->request||replaced)&&!(nv->flags&E25_NF_DEFER_WIDGET))", close)
        self.assertLess(close.index("restore_root_stock(p,nv)"), close.index("E25_NF_CLEANED"))
        installer = Path(__file__).with_name("installer.c").read_text()
        self.assertIn("e25_cleanup_boundary(nv.flags,&close_state)", installer)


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
        self.assertNotIn("e25_icon_tex_start",symbols)
        self.assertNotIn("e25_icon_tex_end",symbols)
        dynamic = subprocess.check_output([readelf, "-dWr", elf], text=True)
        self.assertNotIn("TEXTREL", dynamic)
        self.assertNotIn("RELCOUNT", dynamic)
        for row in dynamic.splitlines():
            if "R_ARM_" not in row:
                continue
            address = int(row.split()[0], 16)
            self.assertFalse(blob <= address < end)
            self.assertFalse(code <= address < code + code_size)


class FreezeHardeningContract(unittest.TestCase):
    def test_discovery_returns_before_writes_and_smoke_skips_backend(self):
        source = Path(__file__).with_name("installer.c").read_text()
        main = source[source.index("int main("):]
        self.assertIn("fd=open(MEM,discover_only?0:2)", source)
        self.assertLess(main.index("E25_DISC_ONLY_DONE"), main.index("assets()"))
        self.assertIn("if(!smoke&&!close_diag)close_flags=E25_NF_CLOSE_STOCK|E25_NF_STAR_SELECTED|E25_NF_MULTICYCLE", main)
        self.assertIn("E25_WD_PHASE_TIMEOUT", main)

    def test_callbacks_try_once_and_render_uses_stock_icon(self):
        source = Path(__file__).with_name("preview.c").read_text()
        lock = source[source.index("static LOCAL int lock("):source.index("static LOCAL void unlock(")]
        self.assertNotIn("for(", lock)
        self.assertEqual(lock.count("__atomic_compare_exchange_n"), 1)
        paint = source[source.index("static LOCAL int paint_icon("):source.index("static LOCAL int restore_icon(")]
        self.assertIn("nv->icon_ops", paint)
        self.assertNotIn("create_image", paint)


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


    def test_icon_restore_requires_geometry_and_mode_readback(self):
        tools = Path(__file__).parent
        helper = (tools / "icon_code.c").read_text()
        self.assertIn("nv->icon_geometry[j]=icon_geometry", helper)
        self.assertIn("nv->icon_mode=ICON_BYTE", helper)
        self.assertIn("icon_geometry(icon,j)!=saved[j]){nv->icon_failure=0x50u;return 0;", helper)
        self.assertIn("ICON_BYTE(icon,0x21)!=nv->icon_mode){nv->icon_failure=0x54u;return 0;", helper)
        preview = (tools / "preview.c").read_text()
        restore = preview[preview.index("static LOCAL int restore_icon("):]
        self.assertLess(restore.index("nv,2u))return 0"), restore.index("m->restore_mask|=0x20u"))


    def test_stock_rows_keep_placement_before_resources_without_topbar_gate(self):
        tools = Path(__file__).parent
        preview = (tools / "preview.c").read_text()
        render = preview[preview.index("void e25_render("):]
        stock_rows = render[render.index("    }else{", render.index("u32 cat=W(w,0x1d4)")):]
        self.assertIn("paint_icon(p,nv)", stock_rows)
        self.assertNotIn("if(topbar(p,nv))", stock_rows)
        helper = (tools / "icon_code.c").read_text()
        self.assertLess(helper.index("nv->icon_rect,1"), helper.index("u32 id=nv->icon_id"))
        self.assertIn("nv->icon_failure=mode==1u?0x30u:0x40u", helper)
        installer = (tools / "installer.c").read_text()
        self.assertIn('hex("E25_BACKEND_ERROR",smoke?0u:error)', installer)
        self.assertIn('note("E25_SMOKE_ICON_NOT_VERIFIED")', installer)


    def test_dirty_astro_close_defers_widget_and_waits_for_stock_return(self):
        tools = Path(__file__).parent
        preview = (tools / "preview.c").read_text()
        close = preview[preview.index("u32 e25_close_pre("):preview.index("int e25_render_pre(")]
        self.assertIn("if(nv->render_count&&(nv->flags&(E25_NF_CLOSE_DIAG|E25_NF_CLOSE_STOCK)))nv->flags|=E25_NF_DEFER_WIDGET", close)
        self.assertNotIn("restore_text(", close)
        self.assertIn("guard_apply(self,nv,1,astro)", close)
        entry = (tools / "entry.S").read_text()
        wrapper = entry[entry.index("e25_close_start:"):entry.index("e25_render_start:")]
        self.assertLess(wrapper.index("mov r6,#2"), wrapper.index("blx r12"))
        self.assertLess(wrapper.index("blx r12"), wrapper.index("mov r6,#3"))
        installer = (tools / "installer.c").read_text()
        self.assertIn("close_stage==3u", installer)
        self.assertIn('note("E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED");return 2;', installer)


    def test_close_modes_disable_label_setters_and_isolate_stock_handoff(self):
        tools = Path(__file__).parent
        preview = (tools / "preview.c").read_text()
        for setter in ("0x10d26b", "0x10dcc5", "paint_text(", "restore_text("):
            self.assertNotIn(setter, preview[preview.index("int e25_render_pre("):])
        self.assertIn("current&&(nv->flags&E25_NF_CLOSE_STOCK)&&(nv->render_count||(nv->flags&E25_NF_TEXT_TRIAL)||!(nv->flags&E25_NF_CLOSE_DIAG))", preview)
        self.assertLess(preview.index("?restore_root_stock(p,nv):root_stock_ok(p,nv)"), preview.index("W(mgr,0)=nv->stock_vtbl"))
        self.assertIn("if(!(nv->flags&E25_NF_MULTICYCLE))return 0", preview)
        installer = (tools / "installer.c").read_text()
        self.assertIn('"--close-no-labels"', installer)
        self.assertIn('"--close-stock"', installer)
        self.assertIn("if(!smoke&&!close_diag&&!assets())", installer)


    def test_close_stock_manager_handoff_is_accepted_and_verified(self):
        tools = Path(__file__).parent
        preview = (tools / "preview.c").read_text()
        close = preview[preview.index("u32 e25_close_pre("):preview.index("int e25_render_pre(")]
        self.assertLess(close.index("if(W(mgr,0)==nv->stock_vtbl)"), close.index("nv->flags&=~E25_NF_MGR_PATCHED"))
        self.assertLess(close.index("nv->flags&=~E25_NF_MGR_PATCHED"), close.index("m->close_prep=3u"))
        installer = (tools / "installer.c").read_text()
        check = installer[installer.index("static int hook_ok("):installer.index("static void build_native(")]
        self.assertIn("mgr!=vu+MGRSTOCK||!(nv.flags&E25_NF_CLOSE_STOCK)", check)
        self.assertIn("offsetof(struct e25_native,flags),&flags", check)
        self.assertIn("(E25_NF_CLOSE_STOCK|E25_NF_DEFER_WIDGET|E25_NF_PUBLISHED)", check)
        self.assertIn("(nv.flags&(E25_NF_PUBLISHED|E25_NF_MGR_PATCHED))||mf.err", installer)


    def test_smoke_uses_stock_handoff_without_text_hook(self):
        tools = Path(__file__).parent
        installer = (tools / "installer.c").read_text()
        self.assertIn("u32 close_flags=(smoke||close_stock||text_trial)?E25_NF_CLOSE_STOCK:0u", installer)
        self.assertIn('note("E25_SMOKE_CORE_RESTORED_WIDGET_UNCONFIRMED");return 2;', installer)

    def test_text_trial_has_relocatable_interworking(self):
        import os
        import shutil
        import subprocess
        tools = Path(__file__).parent
        elf = Path(os.environ.get("E25_TEST_ELF", tools.parents[1] / "tests/e25_menu/e25_preview.elf"))
        objdump = shutil.which("llvm-objdump") or "/opt/homebrew/opt/llvm/bin/llvm-objdump"
        dis = subprocess.check_output([objdump, "-d", str(elf)], text=True)
        entry = dis.split("<e25_label_entry>:", 1)[1].split("\n\n", 1)[0]
        self.assertRegex(entry, r"blx\s+0x[0-9a-f]+ <e25_trial_label>")
        label = dis.split("<e25_trial_label>:", 1)[1].split("\n\n", 1)[0]
        self.assertRegex(label, r"blx\s+0x[0-9a-f]+ <e25_title>")

    def test_session_dispatch_requires_verified_close_and_stock(self):
        source = Path(__file__).with_name("installer.c").read_text()
        main = source[source.index("int main("):]
        gate = main.index("if(m.seq!=seen&&e25_session_ungranted")
        dispatch = main.index("e25_dispatch(&check.lc)", gate)
        self.assertIn("session_snapshot(m.close_cycle,busy,&check)", main[gate:dispatch])
        self.assertIn("e25_session_ungranted(nv.flags,m)&&session_stock()", source)

    def test_hidden_ui_waits_for_stock_visibility(self):
        source = Path(__file__).with_name("ui_backend.inc").read_text()
        self.assertIn("if(*v==1)return 2;", source)
        apply = source.split("static int ui_apply", 1)[1].split("static int ui_tick", 1)[0]
        self.assertLess(apply.index("if(rc!=1)return rc"), apply.index("wr(UI_LOCAL"))
        restore = source.split("static int ui_restore", 1)[1]
        self.assertIn("i<40", restore)
        self.assertIn("redraw=rc==1", restore)
        self.assertIn("redraw&&ui_stock()", restore)
        self.assertIn("E25_UI_STOCK_PAIR_UNCONFIRMED", restore)

    def test_module_dispatch_precedes_rearm(self):
        source = Path(__file__).with_name("installer.c").read_text().split("int main(", 1)[1]
        steps = ("wr(gate,&busy", "session_snapshot(m.close_cycle,busy,&check)",
                 "e25_modules_apply(&modules,desired", "wr(gate,&idle",
                 "session_snapshot(m.close_cycle,0,&check)", "wr(addr,&m.close_cycle")
        self.assertEqual(sorted(source.index(step) for step in steps),
                         [source.index(step) for step in steps])
        for ui in ("ui_begin(", "ui_tick(", "ui_restore("):
            self.assertNotIn(ui, source)

    def test_worker_checks_fresh_receipts(self):
        root = Path(__file__).parent
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            worker = folder / "worker.sh"
            source = (root / "worker.sh").read_text()
            worker.write_text(source.replace("/tmp_network", work)
                              .replace("/sbin/insmod", str(folder / "insmod"))
                              .replace("/bin/busybox grep", "grep")
                              .replace(" dmesg |", ' cat "$E25_TEST_LOG" |'))
            insmod = folder / "insmod"
            insmod.write_text('#!/bin/sh\nprintf "%s\\n" "$1" >> "$E25_TEST_CALLS"\n'
                              '[ -z "$E25_TEST_RECEIPT" ] || printf "%s\\n" "$E25_TEST_RECEIPT" >> "$E25_TEST_LOG"\n'
                              'exit 1\n')
            insmod.chmod(0o700)
            log, calls = folder / "dmesg", folder / "calls"
            log.touch()
            env = dict(os.environ, E25_TEST_LOG=str(log), E25_TEST_CALLS=str(calls))

            def run(action, receipt=""):
                return subprocess.run(["sh", str(worker), action], text=True, capture_output=True,
                                      env=dict(env, E25_TEST_RECEIPT=receipt), check=False)

            self.assertEqual(run("lim28_on").returncode, 2)
            self.assertFalse(calls.exists())
            for name in ("a7m3_bulb14_on", "a7m3_bulb14_off", "a7m3_lim28_on", "a7m3_lim28_off"):
                (folder / f"{name}.ko").write_bytes(b"host fixture")
            result = run("bulb_on", "a7m3_bulb14: PATCH_OK changed 96-byte verified; experimental")
            self.assertEqual(result.returncode, 0)
            self.assertIn("LINUX_READBACK_ONLY_RTOS_UNVERIFIED", result.stdout)
            self.assertIn("E25_STOP_BULB_NO_FRESH_LOG", run("bulb_on").stdout)
            self.assertEqual(run("lim28_on", "a7m3_lim28: PATCH_REFUSED").returncode, 3)
            self.assertEqual(run("bulb_off", "a7m3_bulb14: RESTORE_OK already 96-byte verified; experimental").returncode, 0)
            self.assertEqual(run("lim28_on", "a7m3_lim28: PATCH_OK changed target 00->01 8-byte window verified; experimental").returncode, 0)
            self.assertEqual(run("lim28_off", "a7m3_lim28: RESTORE_OK changed target 01->00 8-byte window verified; experimental").returncode, 0)
            self.assertEqual(run("lim28_on", "a7m3_lim28: PATCH_OK already target 01->01 8-byte window verified; experimental").returncode, 0)
            self.assertEqual(run("lim28_off", "a7m3_lim28: RESTORE_OK already target 00->00 8-byte window verified; experimental").returncode, 0)
            self.assertEqual(run("lim28_off", "a7m3_lim28: RESTORE_OK changed target 01->ff 8-byte window verified; experimental").returncode, 3)

    def test_default_two_titles_use_stock_values_and_rearm(self):
        root = Path(__file__).parent
        source = (root / "installer.c").read_text()
        self.assertIn("prop_patch(row0,5,0x0e,E25_EXT_BULB)", source)
        self.assertIn("prop_patch(row1,5,0x0e,E25_EXT_LIM28)", source)
        self.assertIn("E25_NF_MULTICYCLE|E25_NF_TEXT_TRIAL", source)
        self.assertIn("prop_load(cc+CC_OPTOFF_TEMPLATE", source)
        self.assertIn("prop_load(cc+CC_OPTON_TEMPLATE", source)
        self.assertIn("E25_LIVE_ENTER_AFTER_CLOSE_CYCLE", source)
        entry = (root / "entry.S").read_text()
        self.assertIn('.Lbulb: .asciz "14-bit Bulb"', entry)
        self.assertIn('.Llim28: .asciz "Disable Star Eater"', entry)
        render = (root / "preview.c").read_text().split("int e25_render_pre(", 1)[1]
        self.assertLess(render.index("m->rearm_cycle!=m->close_cycle"), render.index("E25_HELPER_ARM_TEXT"))
        self.assertLess(render.index("E25_HELPER_ARM_TEXT"), render.index("r[2]=7u"))

    def test_rearm_drops_only_stale_widget_snapshot(self):
        source = Path(__file__).with_name("preview.c").read_text()
        render = source[source.index("int e25_render_pre("):]
        gate = render.index("m->rearm_cycle!=m->close_cycle")
        forget = render.index("nv->icon_saved=0")
        publish = render.index("nv->flags|=E25_NF_PUBLISHED")
        self.assertLess(gate, forget)
        self.assertLess(forget, publish)
        self.assertNotIn("restore_icon", render[gate:forget])
        self.assertNotIn("m->lc", render[gate:publish])

    def test_cancelled_close_cannot_trigger_host_unhook(self):
        tools = Path(__file__).parent
        preview = (tools / "preview.c").read_text()
        close = preview[preview.index("u32 e25_close_pre("):preview.index("int e25_render_pre(")]
        cancelled = close.index("if(cancel||")
        self.assertLess(cancelled, close.index("nv->flags&=~E25_NF_MENU_OPEN"))
        self.assertIn("nv->flags|=E25_NF_MENU_OPEN;\n                unlock(m);return 1;", close[cancelled:])
        installer = (tools / "installer.c").read_text()
        stop = '{note("E25_STOP_CLOSE_CANCELLED_POWER_CYCLE");return 1;}'
        for stage in ("m.close_stage", "close_stage", "mf.close_stage"):
            self.assertIn(f"if({stage}==4u){stop}", installer)
        self.assertLess(installer.index(f"if(mf.close_stage==4u){stop}"), installer.index("if(!host_restore_root(&nv))"))


if __name__ == "__main__":
    unittest.main()
