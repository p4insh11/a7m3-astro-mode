/* Host mock regression for the E25 device-side lifecycle model.
 * Mirrors tools/e25_lifecycle_model/{test_lifecycle,test_integration_contract,
 * test_display_contract,test_sequences}.py so the C model used on-device is
 * proven equivalent to the passing host contract before any firmware work.
 * No camera, firmware access, or native event IDs. */
#include <stdio.h>
#include <limits.h>
#include <assert.h>
#include <string.h>
#include "preview.h"
#include "root_contract.h"
#include "e25_lifecycle.inc"
#include "module_backend.h"

/* edit: begin + move to an absolute value + optional confirm (as in
 * test_sequences.py). move() wraps within the field limit. */
static void edit(struct e25_lifecycle *L, u32 gen, u32 field, u32 value, int confirm) {
    e25_begin(L, gen, field);
    e25_move(L, gen, (int)value - (int)e25_get(&L->confirmed, field));
    if (confirm) e25_confirm(L, gen);
}

/* Converge applied to confirmed: first settle any already-dispatched request,
 * then dispatch and verify each remaining pending snapshot. */
static void drain(struct e25_lifecycle *L) {
    if (L->inflight) {
        struct e25_settings snap = L->inflight_snapshot;
        assert(e25_complete(L, L->inflight, &snap, 1));
    }
    while (e25_dispatch(L)) {
        struct e25_settings snap = L->inflight_snapshot;
        assert(e25_complete(L, L->inflight, &snap, 1));
    }
}

static void make_settings(struct e25_settings *s, u32 mode, u32 bright, u32 evf, u32 bulb) {
    s->mode = mode; s->brightness = bright; s->evf = evf; s->bulb = bulb; s->lim28 = 0;
}

static void state_of(struct e25_settings *s, u32 idx) {
    s->mode = idx % 3; idx /= 3;
    s->brightness = idx % 2; idx /= 2;
    s->evf = idx % 2; idx /= 2;
    s->bulb = idx % 2;
    s->lim28 = 0;
}

/* --- test_lifecycle.py: single-field draft/desired/applied separation (252) --- */
static void test_lifecycle_sweep(void) {
    int initial, target, confirmed, exit_class, ack_first;
    int count = 0;
    for (initial = 0; initial < 3; initial++)
    for (target = 0; target < 3; target++)
    for (confirmed = 0; confirmed < 2; confirmed++)
    for (exit_class = 0; exit_class < 7; exit_class++)
    for (ack_first = 0; ack_first < 2; ack_first++) {
        struct e25_lifecycle L;
        u32 expected;
        e25_init(&L);
        L.confirmed.mode = (u32)initial;
        L.applied.mode = (u32)initial;
        e25_open(&L, 1);
        edit(&L, 1, E25_MODE, (u32)target, 0);   /* edit -> draft only */
        if (confirmed) e25_confirm(&L, 1);
        if (ack_first) drain(&L);
        e25_close(&L, 1);
        expected = (u32)(confirmed ? target : initial);
        assert(L.confirmed.mode == expected);
        e25_open(&L, 2);
        e25_close(&L, 1);    /* late old-owner close */
        e25_confirm(&L, 1);  /* late old-owner confirm */
        assert(L.owner == 2);
        assert(L.confirmed.mode == expected);
        drain(&L);
        assert(L.applied.mode == expected);
        count++;
    }
    printf("E25_LIFECYCLE_HOST_PASS %d single-field cases; no device access\n", count);
}

/* --- test_integration_contract.py: multi-field serialized backend (384+40) --- */
static void test_integration(void) {
    static const int LIMITS[E25_NFIELDS] = {3, 2, 2, 2};
    static const int deltas[4] = {-31, -1, 1, 32};
    int count = 0;
    int field, di, committed, exit_class, when;
    for (field = 0; field < E25_NFIELDS; field++)
    for (di = 0; di < 4; di++)
    for (committed = 0; committed < 2; committed++)
    for (exit_class = 0; exit_class < 6; exit_class++)
    for (when = 0; when < 2; when++) {
        struct e25_lifecycle L;
        int expected;
        e25_init(&L);
        if (field == E25_BRIGHTNESS || field == E25_EVF) {
            L.confirmed.mode = 1; L.applied.mode = 1;   /* dependent fields need active mode */
        }
        e25_open(&L, 1);
        e25_begin(&L, 1, (u32)field);
        e25_move(&L, 1, deltas[di]);
        if (committed) e25_confirm(&L, 1);
        expected = committed ? (deltas[di] % LIMITS[field]) : 0;
        if (expected < 0) expected += LIMITS[field];
        if (when == 0) drain(&L);
        e25_close(&L, 1);
        e25_open(&L, 2);
        e25_begin(&L, 2, (u32)field);
        e25_open(&L, 2);
        e25_close(&L, 1);
        e25_confirm(&L, 1);
        assert(L.owner == 2);
        assert(L.draft_field == (u32)field);
        assert((int)L.draft_value == expected);
        if (when == 1) drain(&L);
        assert(e25_eq(&L.confirmed, &L.applied));
        assert((int)e25_get(&L.confirmed, (u32)field) == expected);
        count++;
    }

    /* burst while a prior revision is in flight */
    {
        struct e25_lifecycle L;
        struct e25_settings first_snap;
        u32 first_rev;
        e25_init(&L);
        e25_open(&L, 1);
        edit(&L, 1, E25_MODE, 1, 1);              /* rev1 {1,0,0,0} */
        assert(e25_dispatch(&L));
        first_rev = L.inflight;
        first_snap = L.inflight_snapshot;
        edit(&L, 1, E25_MODE, 2, 1);              /* mode 2 */
        edit(&L, 1, E25_BRIGHTNESS, 1, 1);        /* bright 1 */
        edit(&L, 1, E25_BULB, 1, 1);              /* bulb 1 */
        assert(!e25_dispatch(&L));                /* still in flight */
        assert(e25_complete(&L, first_rev, &first_snap, 1));
        assert(L.applied.mode == 1);
        assert(L.confirmed.mode == 2);
        assert(e25_dispatch(&L));                 /* latest snapshot */
        assert(L.inflight_snapshot.mode == 2);
        assert(L.inflight_snapshot.brightness == 1);
        assert(L.inflight_snapshot.bulb == 1);
        assert(L.inflight_snapshot.evf == 0);
        assert(!e25_complete(&L, first_rev, &first_snap, 1));   /* stale rejected */
        e25_close(&L, 1);
        e25_open(&L, 2);
        drain(&L);
        assert(e25_eq(&L.applied, &L.confirmed));
    }

    /* failed completion cannot be represented as stock or as a new success */
    {
        struct e25_lifecycle L;
        struct e25_settings snap;
        u32 rev;
        e25_init(&L);
        e25_open(&L, 1);
        e25_begin(&L, 1, E25_MODE); e25_move(&L, 1, 1); e25_confirm(&L, 1);
        assert(e25_dispatch(&L));
        snap = L.inflight_snapshot;
        rev = L.inflight;
        assert(!e25_complete(&L, rev, &snap, 0));
        assert(L.failure);
        assert(!e25_dispatch(&L));
        assert(!e25_eq(&L.applied, &L.confirmed));
    }
    printf("E25_INTEGRATION_HOST_PASS %d cases; serialized backend, bursts, late events, failed recovery\n", count);
}

/* --- dependent controls: OFF disables editing, not preferences (40) --- */
static void test_dependency(void) {
    int mode, brightness, evf, exit_kind;
    int count = 0;
    for (mode = 1; mode <= 2; mode++)
    for (brightness = 0; brightness < 2; brightness++)
    for (evf = 0; evf < 2; evf++)
    for (exit_kind = 0; exit_kind < 5; exit_kind++) {
        struct e25_lifecycle L;
        u32 revision;
        int f;
        e25_init(&L);
        e25_open(&L, 1);
        for (f = 0; f < 2; f++) {
            u32 field = (u32)(f == 0 ? E25_BRIGHTNESS : E25_EVF);
            assert(!e25_enabled(&L, field));
            e25_begin(&L, 1, field); e25_move(&L, 1, 1); e25_confirm(&L, 1);
            assert(L.draft_field == E25_NFIELDS);
            assert(L.revision == 0);
        }
        edit(&L, 1, E25_MODE, (u32)mode, 1);
        assert(e25_enabled(&L, E25_BRIGHTNESS));
        assert(e25_enabled(&L, E25_EVF));
        edit(&L, 1, E25_BRIGHTNESS, (u32)brightness, 1);
        edit(&L, 1, E25_EVF, (u32)evf, 1);
        e25_begin(&L, 1, E25_BRIGHTNESS); e25_move(&L, 1, 1);   /* unconfirmed draft */
        e25_close(&L, 1); e25_open(&L, 2);
        assert(L.confirmed.mode == (u32)mode);
        assert(L.confirmed.brightness == (u32)brightness);
        assert(L.confirmed.bulb == 0);
        assert(L.confirmed.evf == (u32)evf);
        edit(&L, 2, E25_MODE, 0, 1);     /* OFF */
        revision = L.revision;
        assert(L.confirmed.mode == 0);
        for (f = 0; f < 2; f++) {
            u32 field = (u32)(f == 0 ? E25_BRIGHTNESS : E25_EVF);
            assert(!e25_enabled(&L, field));
            e25_begin(&L, 2, field); e25_move(&L, 2, 1); e25_confirm(&L, 2);
        }
        assert(L.revision == revision);
        e25_close(&L, 2); e25_open(&L, 3);
        edit(&L, 3, E25_MODE, (u32)(3 - mode), 1);
        assert(L.confirmed.mode == (u32)(3 - mode));
        assert(e25_enabled(&L, E25_BRIGHTNESS));
        assert(e25_enabled(&L, E25_EVF));
        drain(&L);
        assert(e25_eq(&L.applied, &L.confirmed));
        count++;
    }
    printf("E25_DEPENDENCY_HOST_PASS %d preference/exit combos; OFF disables editing; reopening retains preferences\n", count);
}

/* --- test_display_contract.py: presentation (192 + pending/OFF/failure) --- */
static void test_display(void) {
    int mode, bright, evf, bulb, panel, view;
    int n = 0;
    for (mode = 0; mode < 3; mode++)
    for (bright = 0; bright < 2; bright++)
    for (evf = 0; evf < 2; evf++)
    for (bulb = 0; bulb < 2; bulb++)
    for (panel = 0; panel < 2; panel++)
    for (view = 0; view < 4; view++) {
        struct e25_settings s, s2;
        struct e25_display d, d2;
        make_settings(&s, (u32)mode, (u32)bright, (u32)evf, (u32)bulb);
        d = e25_display_state(&s, (u32)panel, (u32)view, 1);
        if (mode == 0 || (panel == 1 && evf == 0)) {
            assert(d.ui == 0 && d.image == 0 && d.level == 0);
        } else if (mode == 1) {
            assert(d.ui == 1 && d.image == 1);
            assert(d.level == (u32)(bright ? 2 : 1));
        } else if (view == 2 || view == 3) {
            assert(d.ui == 0 && d.image == 0 && d.level == 0);
        } else {
            assert(d.ui == 1 && d.image == 0);
            assert(d.level == (u32)(bright ? 2 : 1));
        }
        /* BULB dry-run state is deliberately unrelated to displayed colors */
        make_settings(&s2, (u32)mode, (u32)bright, (u32)evf, (u32)(1 - bulb));
        d2 = e25_display_state(&s2, (u32)panel, (u32)view, 1);
        assert(d.ui == d2.ui && d.image == d2.image && d.level == d2.level);
        d2 = e25_display_state(&s, (u32)panel, (u32)view, 0);
        assert(d2.ui == 2 && d2.image == 2 && d2.level == 2);   /* UNKNOWN */
        n++;
    }

    /* confirmed vs applied appearance, OFF pending, and failure presentation */
    {
        struct e25_lifecycle L;
        struct e25_display d;
        struct e25_settings snap;
        u32 rev;
        e25_init(&L);
        e25_open(&L, 1);
        e25_begin(&L, 1, E25_MODE); e25_move(&L, 1, 2); e25_confirm(&L, 1);   /* 0 -> 2 */
        d = e25_display_state(&L.applied, 0, 0, 1);
        assert(d.ui == 0);                            /* not yet applied */
        drain(&L);
        d = e25_display_state(&L.applied, 0, 0, 1);
        assert(d.ui == 1);                            /* mode 2 UI red */
        e25_begin(&L, 1, E25_MODE); e25_move(&L, 1, 1); e25_confirm(&L, 1);   /* 2 -> 0 (OFF) */
        assert(L.confirmed.mode == 0);
        assert(!e25_enabled(&L, E25_BRIGHTNESS) && !e25_enabled(&L, E25_EVF));
        d = e25_display_state(&L.applied, 0, 0, 1);
        assert(d.ui == 1);                            /* OFF pending: not shown restored */
        drain(&L);
        d = e25_display_state(&L.applied, 0, 0, 1);
        assert(d.ui == 0);                            /* restored to original */
        e25_begin(&L, 1, E25_MODE); e25_move(&L, 1, 1); e25_confirm(&L, 1);   /* 0 -> 1 */
        assert(e25_dispatch(&L));
        snap = L.inflight_snapshot;
        rev = L.inflight;
        assert(!e25_complete(&L, rev, &snap, 0));
        d = e25_display_state(&L.applied, 0, 0, (int)!L.failure);
        assert(d.ui == 2);                            /* UNKNOWN after failure */
    }
    printf("E25_DISPLAY_HOST_PASS %d display combos; pending/OFF/failure presentation checks\n", n);
}

/* --- test_sequences.py: ordered transitions + failure scenarios (2304+32) --- */
static void test_sequences(void) {
    static const u32 ORDERS[2][3] = {
        {E25_BRIGHTNESS, E25_EVF, E25_BULB},
        {E25_BULB, E25_EVF, E25_BRIGHTNESS}
    };
    u32 si, ti, order, timing;
    int n = 0;
    for (si = 0; si < 24; si++)
    for (ti = 0; ti < 24; ti++) {
        struct e25_settings start, target;
        state_of(&start, si);
        state_of(&target, ti);
        for (order = 0; order < 2; order++)
        for (timing = 0; timing < 2; timing++) {
            struct e25_lifecycle L;
            u32 active, i, first_rev = 0;
            int have_first = 0;
            e25_init(&L);
            L.confirmed = L.applied = start;
            e25_open(&L, 1);
            active = target.mode ? target.mode : (start.mode ? start.mode : 1);
            edit(&L, 1, E25_MODE, active, 1);
            if (timing == 1) {
                if (e25_dispatch(&L)) { first_rev = L.inflight; have_first = 1; }
            }
            for (i = 0; i < 3; i++)
                edit(&L, 1, ORDERS[order][i], e25_get(&target, ORDERS[order][i]), 1);
            edit(&L, 1, E25_MODE, target.mode, 1);
            edit(&L, 1, E25_BULB, 1 - target.bulb, 0);   /* abandoned draft */
            e25_close(&L, 1);
            e25_open(&L, 2);
            e25_begin(&L, 2, E25_BULB);
            e25_move(&L, 2, 1);
            {
                u32 pf = L.draft_field;
                u32 pv = L.draft_value;
                e25_move(&L, 1, 31);
                e25_begin(&L, 1, E25_MODE);
                e25_open(&L, 1);
                e25_confirm(&L, 1);
                e25_close(&L, 1);
                assert(L.owner == 2);
                assert(L.draft_field == pf);
                assert(L.draft_value == pv);
            }
            e25_close(&L, 2);
            assert(e25_eq(&L.confirmed, &target));
            assert(L.draft_field == E25_NFIELDS);
            if (have_first) {
                struct e25_settings snap = L.inflight_snapshot;
                assert(e25_complete(&L, first_rev, &snap, 1));
            }
            drain(&L);
            assert(e25_eq(&L.applied, &target));
            e25_open(&L, 3);
            assert(e25_enabled(&L, E25_BRIGHTNESS) == (target.mode != 0));
            assert(e25_enabled(&L, E25_EVF) == (target.mode != 0));
            {
                int panel, view;
                for (panel = 0; panel < 2; panel++)
                for (view = 0; view < 4; view++) {
                    struct e25_display d = e25_display_state(&L.applied, (u32)panel, (u32)view, 1);
                    int original = (target.mode == 0) || (panel == 1 && !target.evf);
                    original |= (target.mode == 2 && (view == 2 || view == 3));
                    assert((d.ui == 0) == original);
                    assert((d.image == 1) == (!original && target.mode == 1));
                }
            }
            n++;
        }
    }
    /* failure scenarios: 32 */
    {
        int failures = 0;
        for (ti = 0; ti < 24; ti++) {
            struct e25_settings target;
            int wrong;
            state_of(&target, ti);
            if (target.mode == 0) continue;
            for (wrong = 0; wrong < 2; wrong++) {
                struct e25_lifecycle L;
                struct e25_settings job, ack;
                struct e25_display d;
                u32 rev, revision;
                e25_init(&L);
                e25_open(&L, 1);
                edit(&L, 1, E25_MODE, target.mode, 1);
                assert(e25_dispatch(&L));
                job = L.inflight_snapshot;
                rev = L.inflight;
                edit(&L, 1, E25_BRIGHTNESS, target.brightness, 1);
                edit(&L, 1, E25_EVF, target.evf, 1);
                edit(&L, 1, E25_BULB, target.bulb, 1);
                revision = L.revision;
                ack.mode = ack.brightness = ack.evf = ack.bulb = 0;
                if (!wrong) ack = job;
                assert(!e25_complete(&L, rev, &ack, wrong));
                assert(L.failure);
                assert(!e25_dispatch(&L));
                e25_close(&L, 1);
                e25_open(&L, 2);
                edit(&L, 2, E25_MODE, 0, 1);
                assert(L.revision == revision);
                d = e25_display_state(&L.applied, 0, 0, (int)!L.failure);
                assert(d.ui == 2);
                failures++;
            }
        }
        printf("E25_SEQUENCES_HOST_PASS %d ordered transitions; %d failure scenarios\n", n, failures);
    }
}

static void test_closed_editor(void) {
    struct e25_lifecycle L;
    e25_init(&L);
    assert(L.owner == 0 && L.draft_field == E25_NFIELDS);
    edit(&L, 0, E25_MODE, 2, 1);
    assert(L.confirmed.mode == 0 && L.draft_field == E25_NFIELDS);
    e25_open(&L, 1);
    edit(&L, 1, E25_MODE, 2, 1);
    e25_close(&L, 1);
    edit(&L, 0, E25_MODE, 0, 1);
    assert(L.confirmed.mode == 2 && L.draft_field == E25_NFIELDS);
    e25_open(&L, 2);
    e25_close(&L, 1);
    assert(L.owner == 2);
    puts("E25_CLOSED_EDITOR_PASS");
}

/* Host-only contract: editor ownership and confirmed revisions are distinct.
 * A reopen is not a new settings change; stale editor events cannot commit.
 * This exercises the pure model, not the device transport. */
static void test_confirmed_revision_reentry(void) {
    struct e25_lifecycle L;
    struct e25_settings snapshot;
    u32 revision;
    e25_init(&L);
    e25_open(&L, 1);
    edit(&L, 1, E25_MODE, 2, 1);
    revision = L.revision;
    assert(revision != 0 && L.applied_revision == 0);
    e25_close(&L, 1);
    e25_open(&L, 2);
    assert(L.owner == 2 && L.confirmed.mode == 2);
    assert(L.revision == revision);
    edit(&L, 2, E25_MODE, 2, 1);
    assert(L.revision == revision && L.draft_field == E25_NFIELDS);
    e25_begin(&L, 2, E25_MODE);
    e25_move(&L, 2, 1);
    e25_confirm(&L, 1);
    assert(L.revision == revision && L.confirmed.mode == 2);
    assert(L.draft_field == E25_MODE);
    e25_close(&L, 2);
    assert(L.draft_field == E25_NFIELDS);
    assert(e25_dispatch(&L));
    snapshot = L.inflight_snapshot;
    assert(snapshot.mode == 2 && L.applied.mode == 0);
    assert(!e25_complete(&L, 0, &snapshot, 1));
    assert(!e25_complete(&L, revision + 1, &snapshot, 1));
    assert(L.inflight == revision && L.applied_revision == 0);
    assert(e25_complete(&L, revision, &snapshot, 1));
    assert(L.applied.mode == 2 && L.applied_revision == revision);
    assert(!e25_complete(&L, revision, &snapshot, 1));
    assert(!e25_dispatch(&L));
    puts("E25_CONFIRMED_REVISION_REENTRY_PASS");
}

static void test_row_labels(void) {
    char text[32];
    e25_format_label(text, "Display Mode 2", 1, 1, 0);
    assert(strcmp(text, ">  Display Mode 2") == 0);
    e25_format_label(text, "Bright HIGH", 1, 1, 1);
    assert(strcmp(text, ">* Bright HIGH") == 0);
    e25_format_label(text, "EVF OFF", 1, 0, 0);
    assert(strcmp(text, "   EVF OFF") == 0);
    e25_format_label(text, "OK MENU exit", 0, 0, 0);
    assert(strcmp(text, "OK MENU exit") == 0);
    e25_format_label(text, "0123456789012345678901234567890123456789", 1, 1, 1);
    assert(strlen(text) == 31 && text[3] == '0');
    puts("E25_ROW_LABELS_PASS");
}

static void test_stock_icon_resources(void) {
    assert(e25_stock_star_resource(6,1)==0x020cc117u);
    assert(e25_stock_star_resource(7,1)==0x020cc12fu);
    assert(e25_stock_star_resource(1,1)==0x020cc117u);
    assert(e25_stock_star_resource(7,0)==0x020cc117u);
    assert(e25_stock_star_resource(0,1)==0x020cc117u);
    assert(e25_stock_star_resource(8,1)==0x020cc117u);
    assert(E25_ICON_TOTAL_PAGES==4u);
    puts("E25_STOCK_ICON_RESOURCES_PASS");
}

/* Exercise both winners of the gate/phase interleaving using production
 * predicates and lifecycle operations. This is a host ordering model. */
static void test_backend_editor_exclusion(void) {
    struct e25_marker marker = {0};
    e25_init(&marker.lc);
    e25_open(&marker.lc, 1);
    e25_begin(&marker.lc, 1, E25_MODE);
    e25_move(&marker.lc, 1, 1);
    e25_confirm(&marker.lc, 1);
    e25_close(&marker.lc, 1);
    marker.seq = 1;
    assert(!e25_backend_window(&marker));

    /* Editor already passed the gate while holding phase. */
    marker.phase = 1;
    assert(!e25_entry_paused(&marker));
    marker.backend_busy = 1;
    assert(!e25_backend_window(&marker));
    e25_open(&marker.lc, 2);
    e25_begin(&marker.lc, 2, E25_BRIGHTNESS);
    e25_move(&marker.lc, 2, 1);
    marker.active = 1;
    marker.phase = 0;
    assert(!e25_backend_window(&marker));
    marker.backend_busy = 0;
    assert(marker.seq == 1 && marker.lc.owner == 2);
    assert(marker.lc.draft_field == E25_BRIGHTNESS && marker.lc.draft_value == 1);
    e25_confirm(&marker.lc, 2);
    marker.seq++;
    e25_close(&marker.lc, 2);
    marker.active = 0;

    /* Installer wins: the event takes phase but cannot edit under the gate. */
    marker.backend_busy = 1;
    assert(e25_backend_window(&marker));
    struct e25_lifecycle snapshot = marker.lc;
    assert(e25_dispatch(&snapshot));
    marker.phase = 1;
    assert(e25_entry_paused(&marker));
    marker.phase = 0;
    assert(e25_complete(&snapshot, snapshot.inflight, &snapshot.inflight_snapshot, 1));
    marker.lc = snapshot;
    marker.backend_busy = 0;
    assert(!e25_entry_paused(&marker));
    e25_open(&marker.lc, 3);
    assert(marker.lc.owner == 3 && marker.lc.draft_field == E25_NFIELDS);
    assert(marker.seq == 2 && marker.lc.revision == 2 && marker.lc.applied_revision == 2);
    assert(marker.lc.confirmed.brightness == 1 && marker.lc.applied.brightness == 1);
}

static void test_backend_gate_preserves_fault_cleanup(void) {
    for (unsigned failure = 0; failure < 3; failure++) {
        struct e25_marker marker = {0};
        e25_init(&marker.lc);
        marker.phase = 1;
        assert(!e25_entry_paused(&marker));
        marker.backend_busy = 1; /* installer closed the gate after the check */
        marker.active = 1;
        e25_open(&marker.lc, 1);
        e25_begin(&marker.lc, 1, E25_MODE);
        e25_move(&marker.lc, 1, 1);
        marker.err = failure == 0 ? 16 : 0;
        marker.icon_error = failure == 1;
        /* Case 2 models a failed installer read, with no device error. */
        marker.phase = 0;
        assert(!e25_backend_window(&marker));
        assert(!e25_entry_paused(&marker));
        assert(!e25_close_event(&marker, 4));
        assert(e25_close_event(&marker, 15));

        marker.request = 1;
        assert(!e25_entry_paused(&marker));
        assert(e25_close_event(&marker, 4));
        e25_close(&marker.lc, 1);
        marker.active = 0; /* successful canvas cleanup */
        assert(e25_entry_paused(&marker));
        assert(!e25_backend_window(&marker));
        assert(marker.lc.owner == 0 && marker.lc.draft_field == E25_NFIELDS);
        assert(marker.seq == 0 && marker.lc.revision == 0);
    }
}


static void test_deferred_transition_to_off(void) {
    struct e25_lifecycle state;
    e25_init(&state);
    e25_open(&state, 1);
    edit(&state, 1, E25_MODE, 2, 1);
    e25_close(&state, 1);
    assert(e25_dispatch(&state));
    assert(e25_complete(&state, 1, &state.inflight_snapshot, 1));
    e25_open(&state, 2);
    edit(&state, 2, E25_MODE, 1, 1);
    e25_close(&state, 2);
    assert(e25_dispatch(&state));
    assert(!e25_defer_transition(&state, 1));
    assert(e25_defer_transition(&state, 2));
    assert(!state.failure && !state.inflight);
    assert(state.confirmed.mode == 1 && state.revision == 2);
    assert(state.applied.mode == 2 && state.applied_revision == 1);
    e25_open(&state, 3);
    edit(&state, 3, E25_MODE, 0, 1);
    e25_close(&state, 3);
    assert(e25_dispatch(&state));
    assert(e25_complete(&state, 3, &state.inflight_snapshot, 1));
    assert(state.applied.mode == 0 && state.applied_revision == 3);
}


/* Native seventh-category two-item contract and save-field isolation. */
static void test_native_two_items(void) {
    struct e25_lifecycle L;
    e25_init(&L);
    assert(E25_EXT_BULB == 0x7f02u && E25_EXT_LIM28 == 0x7f03u);
    assert(!e25_native_ext(0x269) && !e25_native_ext(0x7f01u));
    assert(e25_native_ext(E25_EXT_BULB) && e25_native_ext(E25_EXT_LIM28));
    assert(e25_native_get(&L, E25_EXT_BULB) == 0);
    assert(e25_native_get(&L, E25_EXT_LIM28) == 0);
    assert(e25_native_set(&L, E25_EXT_BULB, 2) == 0);
    assert(e25_native_set(&L, E25_EXT_LIM28, 2) == 0);
    assert(e25_native_set(&L, 0x269, 1) == 0);
    assert(e25_native_set(&L, E25_EXT_BULB, 1) == 2);
    assert(e25_native_set(&L, E25_EXT_BULB, 1) == 1);
    assert(e25_native_set(&L, E25_EXT_LIM28, 1) == 2);
    assert(e25_dispatch(&L));
    struct e25_settings snap = L.inflight_snapshot;
    assert(snap.bulb == 1 && snap.lim28 == 1 && snap.mode == 0 && L.inflight == 2);
    assert(e25_complete(&L, L.inflight, &snap, 1));
    assert(e25_native_set(&L, E25_EXT_LIM28, 0) == 2);
    assert(e25_native_get(&L, E25_EXT_BULB) == 1 && e25_native_get(&L, E25_EXT_LIM28) == 0);
    assert(e25_dispatch(&L));
    assert(!e25_complete(&L, L.inflight, &L.inflight_snapshot, 0));
    assert(L.applied.lim28 == 1 && L.failure);
    assert(!e25_native_set(&L, E25_EXT_BULB, 0) && !e25_dispatch(&L));
    puts("E25_NATIVE_TWO_ITEMS_PASS");
}

static void test_native_save_guard(void) {
    u32 c, p, d, ch;
    /* Ordinary stock fields and conditional byte are preserved. */
    ch = e25_native_guard(0, 4, 2, 1, 0, 6, &c, &p, &d);
    assert(ch == 0 && c == 4 && p == 2 && d == 1);
    /* Closing while category 7 is selected clamps to the last legal stock category. */
    ch = e25_native_guard(1, 7, 5, 1, 1, 6, &c, &p, &d);
    assert(ch == 5 && c == 6 && p == 5 && d == 0);
    /* Previous category 7 and conditional flag are cleared on exit. */
    ch = e25_native_guard(1, 6, 7, 1, 1, 4, &c, &p, &d);
    assert(ch == 6 && c == 6 && p == 4 && d == 0);
    /* Event-time guard keeps current category but clamps a stale previous 7. */
    ch = e25_native_guard(0, 7, 7, 1, 1, 5, &c, &p, &d);
    assert(ch == 6 && c == 7 && p == 5 && d == 0);
    /* Stock exit with no ASTRO context keeps conditional save semantics. */
    ch = e25_native_guard(1, 5, 2, 1, 0, 6, &c, &p, &d);
    assert(ch == 0 && c == 5 && p == 2 && d == 1);
    /* Invalid remembered category falls back to category 6. */
    ch = e25_native_guard(1, 7, 0, 1, 1, 0, &c, &p, &d);
    assert(c == 6 && p == 0 && d == 0);
    /* Clamping must not erase the evidence used to clear the save byte. */
    ch = e25_native_guard(1, 7, 5, 1, 0, 6, &c, &p, &d);
    assert(ch == 5 && c == 6 && p == 5 && d == 0);
    ch = e25_native_guard(1, 6, 7, 1, 0, 4, &c, &p, &d);
    assert(ch == 6 && c == 6 && p == 4 && d == 0);
    puts("E25_NATIVE_SAVE_GUARD_PASS");
}

static void test_large_wheel_steps(void) {
    struct e25_lifecycle L;
    e25_init(&L);
    e25_open(&L, 1);
    e25_begin(&L, 1, E25_MODE);
    e25_move(&L, 1, 2);
    e25_move(&L, 1, INT_MAX);
    assert(L.draft_value == (u32)((2 + INT_MAX % 3) % 3));
    e25_move(&L, 1, INT_MIN);
    assert(L.draft_value == (u32)((5 + INT_MAX % 3 + INT_MIN % 3) % 3));

    e25_begin(&L, 1, E25_BULB);
    e25_move(&L, 1, 1);
    e25_move(&L, 1, INT_MAX);
    assert(L.draft_value == 0);
    e25_move(&L, 1, INT_MIN);
    assert(L.draft_value == 0);
}

static void test_root_header(void){
    u32 root[10]={0};
    assert(!e25_root_header(root,0x23456780u));
    root[0]=0x23456780u;
    root[1]=0x43210000u;
    root[2]=6;
    root[6]=6;
    assert(e25_root_header(root,root[0]));
    root[5]=42;
    assert(e25_root_header(root,root[0]));
    root[2]=7;
    assert(!e25_root_header(root,root[0]));
    root[2]=6;
    root[6]=7;
    assert(!e25_root_header(root,root[0]));
    root[5]=1;
    root[1]=0x43210004u;
    root[2]=7;
    assert(!e25_root_owned(root,0,root[0],root[1],1));
    assert(!e25_root_owned(root,E25_NF_PUBLISHED,root[0],root[1]+4,1));
    assert(!e25_root_owned(root,E25_NF_PUBLISHED,root[0],root[1],0));
    assert(e25_root_owned(root,E25_NF_PUBLISHED,root[0],root[1],1));
    root[2]=6;
    assert(e25_root_owned(root,E25_NF_PUBLISHED,root[0],root[1],1));
    root[2]=5;
    assert(!e25_root_owned(root,E25_NF_PUBLISHED,root[0],root[1],1));
    puts("E25_NATIVE_ROOT_HEADER_PASS");
}

static void test_close_handoff_boundary(void){
    struct e25_marker marker={0};
    u32 owned=E25_NF_PUBLISHED|E25_NF_MGR_PATCHED|E25_NF_CLOSE_STOCK;
    /* Event 15 can precede close even if MENU_OPEN was already cleared. */
    assert(!e25_cleanup_boundary(owned,&marker));
    marker.close_stage=5;
    assert(!e25_cleanup_boundary(owned|E25_NF_CLEANED,&marker));
    marker.close_stage=2;
    assert(!e25_cleanup_boundary(E25_NF_CLOSE_STOCK,&marker));
    marker.close_stage=3;
    assert(!e25_cleanup_boundary(owned,&marker));
    assert(e25_cleanup_boundary(E25_NF_CLOSE_STOCK,&marker));
    marker.close_stage=4;
    assert(!e25_cleanup_boundary(E25_NF_CLEANED,&marker));
    marker.close_stage=0;
    assert(e25_cleanup_boundary(E25_NF_CLEANED,&marker));
    puts("E25_CLOSE_HANDOFF_BOUNDARY_PASS");
}

static void test_multicycle_commit(void) {
    struct e25_marker m={0};
    struct e25_settings snap;
    const u32 session=E25_NF_MULTICYCLE|E25_NF_CLOSE_STOCK;
    e25_init(&m.lc);
    for(u32 cycle=1;cycle<=4;cycle++){
        const u32 proc=cycle<=2?E25_EXT_BULB:E25_EXT_LIM28;
        const u32 value=cycle%2;
        m.close_stage=0;
        m.active=1;
        assert(e25_native_set(&m.lc,proc,value)==2);
        assert(!e25_session_closed(session|E25_NF_PUBLISHED|E25_NF_MENU_OPEN,&m));
        m.active=0;
        m.close_cycle=cycle;
        m.close_prep=3;
        m.close_stage=2;
        assert(!e25_session_closed(session,&m));
        m.close_stage=4;
        assert(!e25_session_closed(session,&m));
        m.close_stage=3;
        assert(!e25_session_closed(session|E25_NF_MGR_PATCHED,&m));
        assert(!e25_session_closed(session|E25_NF_MENU_OPEN,&m));
        assert(!e25_session_closed(E25_NF_CLOSE_STOCK,&m));
        assert(e25_session_closed(session,&m));
        assert(e25_dispatch(&m.lc));
        snap=m.lc.inflight_snapshot;
        assert(e25_complete(&m.lc,m.lc.inflight,&snap,1));
        assert(m.lc.applied_revision==cycle);
        assert(snap.mode==0 && (cycle<=2?snap.bulb==value:snap.lim28==value));
        assert(!e25_dispatch(&m.lc));
        assert(e25_session_ungranted(session,&m));
        m.backend_busy=1;
        assert(e25_entry_paused(&m));
        m.backend_busy=0;
        m.rearm_cycle=m.close_cycle;
        assert(!e25_session_ungranted(session,&m));
        assert(!e25_session_ungranted(session|E25_NF_MENU_OPEN,&m));
    }
    puts("E25_MULTICYCLE_COMMIT_PASS");
}

static u32 calls[8], ncalls, fail_call;
static int fake_module(u32 bit, int on) {
    calls[ncalls++] = bit | (on ? 4u : 0u);
    return ncalls == fail_call ? 3 : 0;
}

static void test_module_transitions(void) {
    struct e25_modules state = {0};
    assert(e25_modules_apply(&state, E25_BULB_BIT, fake_module, 0));
    assert(e25_modules_apply(&state, E25_LIM28_BIT, fake_module, 0));
    assert(e25_modules_apply(&state, 0, fake_module, 0));
    assert(ncalls == 4 && calls[0] == 5 && calls[1] == 1 && calls[2] == 6 && calls[3] == 2);
    assert(!state.on && !state.unknown);

    ncalls = 0;
    fail_call = 2;
    assert(!e25_modules_apply(&state, E25_BULB_BIT | E25_LIM28_BIT, fake_module, 0));
    assert(state.on == E25_BULB_BIT && state.unknown == E25_LIM28_BIT);
    assert(!e25_modules_apply(&state, 0, fake_module, 1));
    assert(ncalls == 3 && calls[2] == E25_BULB_BIT);
    assert(!state.on && state.unknown == E25_LIM28_BIT);

    state = (struct e25_modules){.on=E25_BULB_BIT};
    ncalls = 0;
    fail_call = 1;
    assert(!e25_modules_apply(&state, E25_LIM28_BIT, fake_module, 0));
    assert(ncalls == 1 && calls[0] == E25_BULB_BIT);
    assert(!e25_modules_apply(&state, 0, fake_module, 1));
    assert(ncalls == 1 && state.unknown == E25_BULB_BIT);
    puts("E25_MODULE_TRANSITIONS_PASS");
}

int main(void) {
    /* a fresh model is a fresh volatile session, independent of the last */
    struct e25_lifecycle fresh;
    e25_init(&fresh);
    assert(fresh.confirmed.mode == 0 && fresh.confirmed.brightness == 0 &&
           fresh.confirmed.evf == 0 && fresh.confirmed.bulb == 0);

    test_stock_icon_resources();
    test_row_labels();
    test_closed_editor();
    test_confirmed_revision_reentry();
    test_backend_editor_exclusion();
    test_backend_gate_preserves_fault_cleanup();
    test_deferred_transition_to_off();
    test_large_wheel_steps();
    test_lifecycle_sweep();
    test_integration();
    test_dependency();
    test_display();
    test_sequences();
    test_native_two_items();
    test_module_transitions();
    test_native_save_guard();
    test_root_header();
    test_close_handoff_boundary();
    test_multicycle_commit();
    puts("E25_DEVICE_MODEL_HOST_REGRESSION_OK");
    return 0;
}
