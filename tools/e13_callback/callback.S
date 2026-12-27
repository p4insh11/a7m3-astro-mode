/* Original one-shot ARM callback. Only observes the verified native menu object.
 * No native function calls except tail dispatch to the exact original target. */
.syntax unified
.arm
.section .text.e13blob,"ax",%progbits
.balign 4
.global e13_blob_start,e13_blob_end,e13_blob_params
e13_blob_start:
    push {r0-r3,r12,lr}
    adr r12,e13_blob_params
    /* Ignore unrelated/early layout calls without modifying native state. */
    cmp r0,#0
    beq forward
    tst r0,#3
    bne forward
    ldr r2,[r0]
    ldr r3,[r12,#8]
    cmp r2,r3
    bne forward
    movw r2,#0x81ac
    movt r2,#1
    ldr r2,[r0,r2]
    ldr r3,[r12,#12]
    cmp r2,r3
    bne forward
    /* Do not capture partially constructed widgets. */
    movw r2,#0x1840
    ldr r2,[r0,r2]
    ldr r3,[r12,#24]
    cmp r2,r3
    bne forward
    movw r2,#0x2720
    ldr r2,[r0,r2]
    cmp r2,r3
    bne forward
    ldr r2,[r12,#12]
    ldr r2,[r2,#8]
    cmp r2,#6
    bne forward
    ldr r1,[r12,#16]        /* marker page */
    ldrex r2,[r1]
    cmp r2,#0
    bne busy
    mov r2,#1
    strex r3,r2,[r1]
    cmp r3,#0
    bne forward
    str r0,[r1,#4]          /* self */
    ldr r2,[sp,#4]
    str r2,[r1,#8]          /* original r1 */
    ldr r2,[r0,#0x1c8]
    str r2,[r1,#12]         /* tab count before native layout */
    movw r2,#0x1840
    ldr r2,[r0,r2]
    str r2,[r1,#16]         /* seventh icon vptr */
    movw r2,#0x2720
    ldr r2,[r0,r2]
    str r2,[r1,#20]         /* seventh bar vptr */
    ldr r2,[r12,#12]
    ldr r3,[r2,#8]
    str r3,[r1,#24]         /* actual root count */
    ldr r3,[r2,#0x18]
    str r3,[r1,#28]         /* actual root selected */
    push {r1,r7}
    mov r7,#224             /* gettid, read-only native callback identity */
    svc #0
    pop {r1,r7}
    str r0,[r1,#36]
    ldr r0,[r12,#0]         /* slot */
    ldr r3,[r12,#20]        /* expected hook address */
    ldr r12,[r12,#4]        /* exact stock target */
    mov r2,#8
restore_retry:
    ldrex lr,[r0]
    cmp lr,r3
    bne already
    strex lr,r12,[r0]
    cmp lr,#0
    beq restored
    subs r2,r2,#1
    bne restore_retry
    b unconfirmed
already:
    clrex
    cmp lr,r12
    bne unconfirmed
restored:
    mov r2,#1
    b finish
unconfirmed:
    mov r2,#2
finish:
    str r2,[r1,#32]
    dmb ish
    mov r2,#2
    str r2,[r1]
    b forward
busy:
    clrex
forward:
    pop {r0-r3,r12,lr}
    ldr pc,e13_blob_params+4
.balign 4
e13_blob_params:
    .word 0,0,0,0,0,0,0  /* slot, stock, vptr, root, marker, hook, icon vptr */
e13_blob_end:
.section .note.GNU-stack,"",%progbits
