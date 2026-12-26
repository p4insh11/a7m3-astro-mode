/* Single aligned LDR/STR to device memory; synchronous abort fixup.
 * No protection against a bus hang or asynchronous external abort. */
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
.global guarded_mmio_write32
.type guarded_mmio_write32,%function
guarded_mmio_write32:
3:  str r1,[r0]
    mov r0,#0
    bx lr
.size guarded_mmio_write32, .-guarded_mmio_write32
.section .fixup,"ax",%progbits
.align 2
2:  mvn r0,#13
    bx lr
.section __ex_table,"a",%progbits
.align 2
.word 1b,2b
.word 3b,2b
.section .note.GNU-stack,"",%progbits
