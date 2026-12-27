#include "menu_core.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    struct astro_settings s;
    astro_defaults(&s);
    assert(s.mode==ASTRO_STOCK && s.brightness==0 && s.bulb14==0);
    for (unsigned r=0; r<ASTRO_ROWS; r++) {
        const struct astro_row_info *i=astro_row_info(r);
        assert(i && i->name);
        if (!i->implemented) {
            assert(astro_select(&s,r,0)==ASTRO_UNAVAILABLE);
            assert(astro_value(&s,r)==~0u);
        } else {
            for (unsigned x=0; x<i->choices; x++) {
                assert(astro_select(&s,r,x)==ASTRO_OK);
                assert(astro_value(&s,r)==x);
            }
            unsigned old=astro_value(&s,r);
            assert(astro_select(&s,r,i->choices)==ASTRO_INVALID);
            assert(astro_value(&s,r)==old);
        }
    }
    assert(!astro_row_info(ASTRO_ROWS));
    assert(astro_select(&s,ASTRO_ROWS,0)==ASTRO_INVALID);
    assert(astro_select(0,ASTRO_DISPLAY,0)==ASTRO_INVALID);
    astro_defaults(&s);
    assert(!s.mode && s.brightness==0 && !s.bulb14);
    puts("E9_MODEL_PASS (host only; no camera binding)");
}
