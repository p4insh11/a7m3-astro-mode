/* ILCE-7M3 4.03 only. E25 private menu marker and params, shared verbatim by
 * the RAM worker (preview.c) and the installer (installer.c). The layout must
 * be identical in both translation units; only u32 fields, no padding traps. */
#ifndef E25_PREVIEW_H
#define E25_PREVIEW_H

#include "e25_lifecycle.h"

#define E25_PAGE 4096u

/* Original ASTRO icon payload (ELF .rodata -> target anonymous pages). */
#define E25_ICON_TEX_WIDTH    96u   /* 91 px artwork + 5 transparent columns */
#define E25_ICON_TEX_HEIGHT   66u
#define E25_ICON_TEX_BYTES    (E25_ICON_TEX_WIDTH * E25_ICON_TEX_HEIGHT * 2u)
#define E25_ICON_TEX_FRAMES   2u
#define E25_ICON_TEX_TOTAL_BYTES (E25_ICON_TEX_FRAMES * E25_ICON_TEX_BYTES)
#define E25_ICON_TEX_PAGES    7u
#define E25_ICON_CODE_PAGE    3u
#define E25_ICON_TEX_PAGE     4u
#define E25_ICON_TOTAL_PAGES  11u

#define E25_HELPER_RESTORE_ROOT 4u

/* Sticky failures shared by the callbacks and installer. */
#define E25_ERR_OWNER_CHANGED  16u
#define E25_ERR_CHILD_CHANGED  32u

/* Native seventh-category flags (data page). */
#define E25_NF_MENU_OPEN   1u
#define E25_NF_ACTIVE      2u
#define E25_NF_PUBLISHED   4u
#define E25_NF_PUBLISH_PEND 8u
#define E25_NF_CLEAN_PEND  16u
#define E25_NF_CLEANED     32u
#define E25_NF_MGR_PATCHED 64u
#define E25_NF_VERIFY_FAIL 128u
#define E25_NF_READY      256u

struct e25_params {
    u32 slot, stock, vptr, root, marker, hook, obj, cc, vu, renderstock, renderslot, renderhook;
    u32 closestock, pad;
};

/* M3 4.03 CmnViewSettingNode / properties image in the native data page. */
struct e25_prop { int key; u32 type, value; };
struct e25_props { u32 records; int count; };
struct e25_node {
    u32 vptr, children;
    int count;
    u32 props, parent;
    int depth, selected, srnum, index, state;
};

/* Data page (marker + E25_PAGE): built by the installer, used by blob hooks. */
struct e25_native {
    u32 magic, flags;
    u32 root, stock_children;
    u32 top[7];
    struct e25_node cat, page, row0, row1, opt[4];
    u32 cat_kids[1], page_kids[2], row0_kids[2], row1_kids[2];
    struct e25_props cat_pd, page_pd, row0_pd, row1_pd, opt_pd[4];
    struct e25_prop cat_pr[6], page_pr[6], row0_pr[5], row1_pr[5], opt_pr[4][6];
    u32 fake_vtbl[24];
    u32 stock_vtbl, mgr;
    u32 view, widget;
    u32 last_cat, astro_val, bulb_val;
    u32 icon_id, icon_flag, icon_saved;
    u32 label_ids[4], label_mask;
    u32 publish_count, verify_fail, rollback_count;
    u32 enter_count, leave_count, render_count;
    u32 label_render, label_restore, icon_render, icon_restore;
    u32 save_guard, close_guard, manager_patch;
    u32 render_owner;
    u32 icon_ops;                    /* target address of .text.e25icon helper */
    u32 icon_custom_id[2];           /* dynamic res IDs: normal, selected */
    u32 icon_custom_seen;            /* states successfully created (bits 0/1) */
    u32 icon_custom_ready;           /* states currently allocated (bits 0/1) */
    u32 icon_custom_failed;          /* states failed this session (bits 0/1) */
    u32 icon_custom_create;          /* successful dynamic image creations */
    u32 icon_custom_fail;            /* failed dynamic image creations */
    u32 icon_custom_release;         /* dynamic ImageData releases */
    u32 stock_depth, root_publish_selection;
    short icon_rect[4];
    u32 icon_img[4];                 /* two 8-byte libra::ImageData objects */
};

#define E25_TRACE_CAPACITY 256u
struct e25_trace_record { u32 serial, event, context; };

struct e25_marker {
    /* render/UI lifecycle (reused E23B/E24B semantics) */
    u32 phase, request, active, owner, widget, row, render, enter, leave, restore_mask, visited;
    u32 err, unknown, owner_changed, up, down, ok1, ok10, ok104, right, change_mask;
    u32 icon_saved, icon_id, icon_flag, icon_render, icon_restore, icon_error;
    u32 ids[6];
    u32 events[128];                 /* per-event counters for input adaptation */
    /* E25 lifecycle state (draft / confirmed / applied + serialized backend) */
    struct e25_lifecycle lc;
    /* request handshake (worker -> installer -> worker) */
    u32 seq, backend_busy, actual, backend_error;
    /* nav diagnostics (E19/E23B) */
    u32 nav_attempt, nav[6], nav_guard_fail;
    /* E25 diagnostics */
    u32 draft_canceled, confirm_count, last_exit_event, wheel_hits, wheel_unknown;
    u32 reverse_enters, reverse_left_ignored, reverse_left_pending;
    u32 callback_enter,callback_exit;
    u32 trace_head;
    struct e25_trace_record trace[E25_TRACE_CAPACITY];
};

/* The installer raises this gate before taking its settled snapshot.
 * An active editor must keep processing keys and cleanup under phase. */
static inline int e25_entry_paused(const volatile struct e25_marker *m) {
    return !m->active&&__atomic_load_n(&m->backend_busy, __ATOMIC_ACQUIRE)!=0;
}

static inline int e25_close_event(const volatile struct e25_marker *m,u32 event) {
    return m->request||event==5||event==15;
}

static inline int e25_backend_window(const struct e25_marker *m) {
    return m->backend_busy&&!m->phase&&!m->active&&!m->request&&!m->err&&!m->icon_error;
}

#endif /* E25_PREVIEW_H */
