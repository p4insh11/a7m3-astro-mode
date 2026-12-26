/* Single aligned ARM LDR from MMIO, synchronous data abort fixup.
 * Cannot handle a stalled bus or asynchronous external abort. */
.syntax unified
.arm
.text
.align 2
.global guarded_mmio_read32
.type guarded_mmio_read32,%function
guarded_mmio_read32:
1:  ldr r2,[r0]
    str r2,[r1]
    mov r0,#0
    bx lr
.size guarded_mmio_read32, .-guarded_mmio_read32
.section .fixup,"ax",%progbits
.align 2
2:  mvn r0,#13
    bx lr
.section __ex_table,"a",%progbits
.align 2
.word 1b,2b
.section .note.GNU-stack,"",%progbits
