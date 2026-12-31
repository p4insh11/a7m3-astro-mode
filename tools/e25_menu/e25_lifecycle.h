/* E25 lifecycle types, shared by the host mock test and the device RAM worker.
 * Pure data: no camera I/O, no firmware addresses. */
#ifndef E25_LIFECYCLE_H
#define E25_LIFECYCLE_H

typedef unsigned u32;

#define E25_EXT_BULB  0x7f02u
#define E25_EXT_LIM28 0x7f03u

#define E25_BULB_BIT 1u
#define E25_LIM28_BIT 2u

enum {
    E25_MODE = 0,
    E25_BRIGHTNESS = 1,
    E25_EVF = 2,
    E25_BULB = 3,
    E25_NFIELDS = 4
};

/* mode: 0 OFF, 1 full-screen red (Mode 1), 2 UI-only red (Mode 2).
 * brightness: 0 MED, 1 HIGH. evf: 0 original, 1 warm. bulb and lim28: 0 OFF, 1 ON. */
struct e25_settings {
    u32 mode, brightness, evf, bulb, lim28;
};

struct e25_lifecycle {
    u32 generation;                 /* monotonic editor generation */
    u32 owner;                      /* generation owning the editor; 0 = none */
    u32 draft_field;                /* field being edited; E25_NFIELDS = none */
    u32 draft_value;
    struct e25_settings confirmed;  /* user-confirmed target */
    struct e25_settings applied;    /* physically verified state */
    u32 revision;                   /* bumps on every confirmed change */
    u32 applied_revision;
    u32 inflight;                   /* revision currently dispatched; 0 = none */
    struct e25_settings inflight_snapshot;
    u32 failure;                    /* unknown physical state; stop dispatching */
};

/* panel: 0 LCD, 1 EVF; view: 0 shoot, 1 menu, 2 playback, 3 magnify.
 * ui/image: 0 original, 1 red, 2 UNKNOWN. level: 0 inactive, 1 MED, 2 HIGH. */
struct e25_display { u32 ui, image, level; };

#endif /* E25_LIFECYCLE_H */
