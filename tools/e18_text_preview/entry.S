.syntax unified
.arm
.section .text.e18blob,"ax",%progbits
.balign 4
.global e18_blob_start,e18_blob_params
e18_blob_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e18_blob_params
    ldr r12,[r5,#4]
    blx r12
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e18_preview
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
e18_blob_params:
    .space 36
.section .note.GNU-stack,"",%progbits
.section .text.e18blob,"ax",%progbits
.balign 4
.global e18_text
.hidden e18_text
.type e18_text,%function
e18_text:
    adr r1, .Lstrings
    add r0,r1,r0,lsl #5
    bx lr
.balign 4
.balign 32
.Lstrings:
    .asciz "TEST: Red display"
    .balign 32
    .asciz "TEST: Red intensity"
    .balign 32
    .asciz "TEST: 14-bit BULB"
    .balign 32
    .asciz "TEST: Metering"
    .balign 32
    .asciz "TEST: RAW filter"
    .balign 32
    .asciz "TEST ONLY - NO OK"
    .balign 32
.size e18_text, .-e18_text
