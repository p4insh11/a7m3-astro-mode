.section .rodata.e24bassets,"a",%progbits
.macro asset symbol,path
.global \symbol\()_start,\symbol\()_end
\symbol\()_start:
.incbin "\path"
\symbol\()_end:
.balign 4
.endm
asset r1_probe,../../../work/a7m3-403/r1_probe/a7m3_r1_probe.ko
asset worker,worker.sh
.section .note.GNU-stack,"",%progbits
