.section .rodata.e23bassets,"a",%progbits
.macro asset symbol,path
.global \symbol\()_start,\symbol\()_end
\symbol\()_start:
.incbin "\path"
\symbol\()_end:
.balign 4
.endm
asset med_on,../../tests/d17_lcd_red/a7m3_d17_lcd_on.ko
asset med_off,../../tests/d17_lcd_red/a7m3_d17_lcd_off.ko
asset high_on,../../tests/d18_lcd_brightness/a7m3_d18_high_on.ko
asset high_off,../../tests/d18_lcd_brightness/a7m3_d18_high_off.ko
asset worker,worker.sh
.section .note.GNU-stack,"",%progbits
