.section .rodata.e25assets,"a",%progbits
.macro asset symbol,path
.global \symbol\()_start,\symbol\()_end
\symbol\()_start:
.incbin "\path"
\symbol\()_end:
.balign 4
.endm
asset bulb_on,E25_BULB_ON
asset bulb_off,E25_BULB_OFF
#ifdef E25_LIM28_ON
asset lim28_on,E25_LIM28_ON
asset lim28_off,E25_LIM28_OFF
#else
.global lim28_on_start,lim28_on_end,lim28_off_start,lim28_off_end
lim28_on_start:
lim28_on_end:
lim28_off_start:
lim28_off_end:
#endif
.global lim28_embedded
lim28_embedded:
.word (lim28_on_end-lim28_on_start)
asset worker,worker.sh
.section .note.GNU-stack,"",%progbits
