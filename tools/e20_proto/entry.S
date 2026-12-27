.syntax unified
.arm
.section .text.e20blob,"ax",%progbits
.balign 4
.global e20_blob_start,e20_blob_params,e20_render_start
e20_blob_start:
    push {r0-r3,r12,lr}
    adr r2,e20_blob_params
    bl e20_event
    cmp r0,#0
    pop {r0-r3,r12,lr}
    bxne lr
    ldr pc,e20_blob_params+4
.balign 4
e20_render_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e20_blob_params
    ldr r12,[r5,#36]
    blx r12
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e20_render
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
e20_blob_params:
    .space 48
.global e20_text
.hidden e20_text
.type e20_text,%function
e20_text:
    adr r1,.Lstrings
    add r0,r1,r0,lsl #5
    bx lr
.balign 32
.Lstrings:
    .asciz "  Display: OFF"
    .balign 32
    .asciz "  Display: LCD red"
    .balign 32
    .asciz "  Display: UI red"
    .balign 32
    .asciz "  Brightness: MED"
    .balign 32
    .asciz "  Brightness: HIGH"
    .balign 32
    .asciz "  14-bit BULB: OFF"
    .balign 32
    .asciz "  14-bit BULB: ON"
    .balign 32
    .asciz "  Metering: Pending"
    .balign 32
    .asciz "  RAW filter: Pending"
    .balign 32
    .asciz "ASTRO TEST - LEFT EXIT"
    .balign 32
.size e20_text,.-e20_text
.section .note.GNU-stack,"",%progbits
