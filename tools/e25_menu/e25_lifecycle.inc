/* E25 device-side lifecycle model, mirroring the host contract in
 * tools/e25_lifecycle_model/{test_lifecycle,test_integration_contract,
 * test_display_contract,test_sequences}.py
 *
 * Pure C state machine: no camera I/O, no firmware addresses, no native event
 * IDs. Shared verbatim between the host mock test (test_lifecycle.c) and the
 * RAM worker (preview.c), so host regression and device logic stay in sync.
 *
 * Contract:
 *  - editor draft is separate from the confirmed target, which is separate
 *    from the physically verified applied state;
 *  - a draft is committed only by an explicit confirm and is discarded by any
 *    exit/owner change, never committed by a physical exit or button;
 *  - the backend is serial: requests not yet dispatched coalesce to the latest
 *    snapshot, a dispatched request only completes with a matching revision and
 *    a verified snapshot, and a stale or failed acknowledgment must never
 *    overwrite a newer request;
 *  - dependent controls (brightness, EVF) are disabled while the confirmed
 *    display mode is OFF, but OFF disables editing, not remembered preferences.
 */
#include "e25_lifecycle.h"

/* The worker inlines these helpers into the injected RAM blob (so they add no
 * separate blob functions); other users keep them as ordinary inline static. */
#ifndef E25_LC_ATTR
#define E25_LC_ATTR static inline
#endif

/* Format row labels with separate space for selection and draft markers. */
E25_LC_ATTR void e25_format_label(char out[32], const char *label,
                                 int editable, int selected, int draft) {
    unsigned j = 0, i = 0;
    if (editable) {
        out[j++] = selected ? '>' : ' ';
        out[j++] = draft ? '*' : ' ';
        out[j++] = ' ';
    }
    while (j < 31 && label[i]) out[j++] = label[i++];
    out[j] = 0;
}

E25_LC_ATTR u32 e25_field_limit(u32 field) {
    switch (field) {
        case E25_MODE: return 3;
        case E25_BRIGHTNESS: return 2;
        case E25_EVF: return 2;
        case E25_BULB: return 2;
        default: return 1;
    }
}

E25_LC_ATTR u32 e25_get(const struct e25_settings *s, u32 field) {
    switch (field) {
        case E25_MODE: return s->mode;
        case E25_BRIGHTNESS: return s->brightness;
        case E25_EVF: return s->evf;
        case E25_BULB: return s->bulb;
        default: return 0;
    }
}

E25_LC_ATTR void e25_set(struct e25_settings *s, u32 field, u32 v) {
    switch (field) {
        case E25_MODE: s->mode = v; break;
        case E25_BRIGHTNESS: s->brightness = v; break;
        case E25_EVF: s->evf = v; break;
        case E25_BULB: s->bulb = v; break;
        default: break;
    }
}

E25_LC_ATTR int e25_eq(const struct e25_settings *a, const struct e25_settings *b) {
    return a->mode == b->mode && a->brightness == b->brightness &&
           a->evf == b->evf && a->bulb == b->bulb;
}

E25_LC_ATTR void e25_init(struct e25_lifecycle *L) {
    unsigned char *p = (unsigned char *)L;
    unsigned n = sizeof(*L);
    while (n--) *p++ = 0;
    L->draft_field = E25_NFIELDS;
}

E25_LC_ATTR int e25_enabled(const struct e25_lifecycle *L, u32 field) {
    if (field >= E25_NFIELDS) return 0;
    if (field == E25_BRIGHTNESS || field == E25_EVF)
        return L->confirmed.mode != 0;
    return 1;
}

E25_LC_ATTR void e25_open(struct e25_lifecycle *L, u32 generation) {
    if (generation > L->generation) {
        L->generation = generation;
        L->owner = generation;
        L->draft_field = E25_NFIELDS;
    }
}

E25_LC_ATTR void e25_begin(struct e25_lifecycle *L, u32 generation, u32 field) {
    if (generation != 0 && L->owner == generation && e25_enabled(L, field)) {
        L->draft_field = field;
        L->draft_value = e25_get(&L->confirmed, field);
    }
}

/* Change the draft value by delta with wraparound (the wheel / dial steps). */
E25_LC_ATTR void e25_move(struct e25_lifecycle *L, u32 generation, int delta) {
    if (generation != 0 && L->owner == generation && L->draft_field < E25_NFIELDS) {
        u32 field = L->draft_field;
        int v, lim;
        if (!e25_enabled(L, field)) return;
        lim = (int)e25_field_limit(field);   /* 2 or 3 */
        /* Reduce the signed step before adding it to a valid draft value.
         * Constant divisors avoid a freestanding ARM division helper. */
        v = (int)L->draft_value + (lim == 2 ? delta % 2 : delta % 3);
        if (v < 0) v += lim;
        if (v >= lim) v -= lim;
        L->draft_value = (u32)v;
    }
}

E25_LC_ATTR void e25_confirm(struct e25_lifecycle *L, u32 generation) {
    u32 field;
    if (generation == 0 || L->owner != generation || L->draft_field >= E25_NFIELDS || L->failure)
        return;
    field = L->draft_field;
    L->draft_field = E25_NFIELDS;
    if (!e25_enabled(L, field)) return;
    if (e25_get(&L->confirmed, field) != L->draft_value) {
        e25_set(&L->confirmed, field, L->draft_value);
        L->revision++;
    }
}

E25_LC_ATTR void e25_close(struct e25_lifecycle *L, u32 generation) {
    if (generation != 0 && L->owner == generation) {
        L->owner = 0;
        L->draft_field = E25_NFIELDS;
    }
}

/* Serialize physical operations; coalesce only requests not yet dispatched.
 * Returns 1 when a new (revision, snapshot) is now in flight. */
E25_LC_ATTR int e25_dispatch(struct e25_lifecycle *L) {
    if (L->failure || L->inflight || L->applied_revision == L->revision)
        return 0;
    L->inflight = L->revision;
    L->inflight_snapshot = L->confirmed;
    return 1;
}

/* A refused transition performed no I/O. Keep both the confirmed target
 * and the last applied revision, and allow a later explicit OFF. */
E25_LC_ATTR int e25_defer_transition(struct e25_lifecycle *L, u32 revision) {
    if (!revision || L->inflight != revision) return 0;
    L->inflight = 0;
    return 1;
}

/* Complete an in-flight revision. ok==1 and a snapshot equal to the expected
 * one record the verified applied state; otherwise the physical state is
 * unknown (failure) and no further dispatch is attempted. */
E25_LC_ATTR int e25_complete(struct e25_lifecycle *L, u32 revision,
                             const struct e25_settings *verified, int ok) {
    if (!L->inflight || L->inflight != revision) return 0;
    L->inflight = 0;
    if (!ok || !e25_eq(verified, &L->inflight_snapshot)) {
        L->failure = 1;
        return 0;
    }
    L->applied = *verified;
    L->applied_revision = revision;
    return 1;
}

/* E25 display presentation (mirrors test_display_contract.display_state). */
E25_LC_ATTR struct e25_display e25_display_state(const struct e25_settings *s,
                                                 u32 panel, u32 view, int known) {
    struct e25_display d;
    if (!known) { d.ui = 2; d.image = 2; d.level = 2; return d; }
    if (s->mode == 0 || (panel == 1 && !s->evf)) {
        d.ui = 0; d.image = 0; d.level = 0; return d;
    }
    d.level = s->brightness ? 2 : 1;
    if (s->mode == 1) { d.ui = 1; d.image = 1; return d; }
    /* Mode 2 preserves full-screen image inspection (playback / magnify). */
    if (view == 2 || view == 3) { d.ui = 0; d.image = 0; d.level = 0; return d; }
    d.ui = 1; d.image = 0; return d;
}

/* Native two-item extension contract: only these two IDs are handled in RAM. */
E25_LC_ATTR int e25_native_ext(u32 proc) {
    return proc == E25_EXT_ASTRO || proc == E25_EXT_BULB;
}

/* Returns 0 rejected/unknown/invalid/failure, 1 accepted (no change),
 * 2 accepted with a new confirmed revision. Astro ON always requests Mode 2
 * with MED brightness and EVF original/off. */
E25_LC_ATTR int e25_native_set(struct e25_lifecycle *L, u32 proc, u32 value) {
    if (L->failure) return 0;
    if (proc == E25_EXT_ASTRO) {
        if (value > 1u) return 0;
        u32 mode = value ? 2u : 0u;
        if (L->confirmed.mode == mode && L->confirmed.brightness == 0 &&
            L->confirmed.evf == 0) return 1;
        L->confirmed.mode = mode;
        L->confirmed.brightness = 0;
        L->confirmed.evf = 0;
        L->draft_field = E25_NFIELDS;
        L->revision++;
        return 2;
    }
    if (proc == E25_EXT_BULB) {
        if (value > 1u) return 0;
        if (L->confirmed.bulb == value) return 1;
        L->confirmed.bulb = value;
        L->draft_field = E25_NFIELDS;
        L->revision++;
        return 2;
    }
    return 0;
}

E25_LC_ATTR int e25_native_get(const struct e25_lifecycle *L, u32 proc) {
    if (proc == E25_EXT_ASTRO) return L->confirmed.mode ? 1 : 0;
    if (proc == E25_EXT_BULB) return (int)L->confirmed.bulb;
    return -1;
}

/* Save isolation helper: clamp extension category numbers and clear the
 * conditional-save byte only when ASTRO is involved. Ordinary stock
 * categories with legal fields are returned unchanged. */
E25_LC_ATTR u32 e25_native_guard(int clamp_cat, u32 cat, u32 prev, u32 cond,
                                 int astro, u32 last_cat,
                                 u32 *out_cat, u32 *out_prev, u32 *out_cond) {
    u32 changed = 0;
    int clear_cond = astro || cat > 6u || prev > 6u;
    if (last_cat < 1u || last_cat > 6u) last_cat = 6u;
    if (clamp_cat && cat > 6u) { cat = last_cat; changed |= 1u; }
    if (prev > 6u) { prev = last_cat; changed |= 2u; }
    if (clear_cond && cond) { cond = 0; changed |= 4u; }
    *out_cat = cat; *out_prev = prev; *out_cond = cond;
    return changed;
}
