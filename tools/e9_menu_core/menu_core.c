#include "menu_core.h"
static const struct astro_row_info rows[ASTRO_ROWS] = {
    {"Night display", 3, 1}, {"Red intensity", 2, 1},
    {"14-bit BULB", 2, 1}, {"Interval metering", 0, 0}, {"RAW spatial filter", 0, 0}
};
const struct astro_row_info *astro_row_info(unsigned row) {
    return row < ASTRO_ROWS ? &rows[row] : 0;
}
void astro_defaults(struct astro_settings *s) {
    if (s) { s->mode=ASTRO_STOCK; s->brightness=0; s->bulb14=0; }
}
int astro_select(struct astro_settings *s, unsigned row, unsigned value) {
    if (!s || row >= ASTRO_ROWS) return ASTRO_INVALID;
    if (!rows[row].implemented) return ASTRO_UNAVAILABLE;
    if (value >= rows[row].choices) return ASTRO_INVALID;
    if (row == ASTRO_DISPLAY) s->mode = value;
    else if (row == ASTRO_BRIGHTNESS) s->brightness = value;
    else if (row == ASTRO_BULB14) s->bulb14 = value;
    return ASTRO_OK;
}
unsigned astro_value(const struct astro_settings *s, unsigned row) {
    if (!s) return ~0u;
    switch (row) {
    case ASTRO_DISPLAY: return s->mode;
    case ASTRO_BRIGHTNESS: return s->brightness;
    case ASTRO_BULB14: return s->bulb14;
    default: return ~0u;
    }
}
