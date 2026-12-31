#ifndef E25_MODULE_BACKEND_H
#define E25_MODULE_BACKEND_H

#include "e25_lifecycle.h"

struct e25_modules {
    u32 on;
    u32 unknown;
};

/* Deactivate first, then activate. An ambiguous receipt locks out that
 * module for the session. Other verified ON modules can still be restored. */
static inline int e25_modules_apply(struct e25_modules *state, u32 desired,
                                    int (*run)(u32 bit, int on), int cleanup) {
    if (state->unknown && !cleanup) return 0;
    for (int on = 0; on <= 1; ++on) {
        for (u32 bit = E25_BULB_BIT; bit <= E25_LIM28_BIT; bit <<= 1) {
            if ((state->unknown & bit) || !!(desired & bit) != on ||
                !!(state->on & bit) == on)
                continue;
            int result = run(bit, on);
            if (result) {
                state->on &= ~bit;
                if (result != 2 || !on) state->unknown |= bit;
                if (!cleanup) return 0;
            } else if (on) {
                state->on |= bit;
            } else {
                state->on &= ~bit;
            }
        }
    }
    return !state->unknown;
}

#endif
