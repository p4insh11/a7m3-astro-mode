#ifndef ASTRO_MENU_CORE_H
#define ASTRO_MENU_CORE_H
/* Independent settings model, no camera I/O. Values are not Sony process IDs. */
enum astro_row { ASTRO_DISPLAY, ASTRO_BRIGHTNESS, ASTRO_BULB14, ASTRO_METERING, ASTRO_FILTER, ASTRO_ROWS };
enum astro_mode { ASTRO_STOCK, ASTRO_LCD_RED, ASTRO_UI_RED };
enum astro_intensity { ASTRO_MEDIUM, ASTRO_HIGH };
enum astro_result { ASTRO_OK, ASTRO_INVALID, ASTRO_UNAVAILABLE };
struct astro_settings { unsigned mode, brightness, bulb14; };
struct astro_row_info { const char *name; unsigned choices, implemented; /* model support only; no hardware action */ };
const struct astro_row_info *astro_row_info(unsigned row);
void astro_defaults(struct astro_settings *s);
int astro_select(struct astro_settings *s, unsigned row, unsigned value);
unsigned astro_value(const struct astro_settings *s, unsigned row);
#endif
