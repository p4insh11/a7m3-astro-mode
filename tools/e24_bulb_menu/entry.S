.syntax unified
.arm
.section .text.e24blob,"ax",%progbits
.balign 4
.global e24_blob_start,e24_blob_params,e24_render_start
e24_blob_start:
    push {r0-r3,r12,lr}
    adr r2,e24_blob_params
    bl e24_event
    cmp r0,#0
    pop {r0-r3,r12,lr}
    bxne lr
    ldr pc,e24_blob_params+4
.balign 4
e24_render_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e24_blob_params
    ldr r12,[r5,#36]
    blx r12
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e24_render
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
e24_blob_params:
    .space 48
.global e24_text
.hidden e24_text
.type e24_text,%function
e24_text:
    adr r1,.Lstrings
    add r0,r1,r0,lsl #5
    bx lr
.balign 32
.Lstrings:
    .asciz "  Display: unchanged"
    .balign 32
    .asciz "  Display: LCD red"
    .balign 32
    .asciz "  Display: UI red"
    .balign 32
    .asciz "  Brightness: unchanged"
    .balign 32
    .asciz "  Brightness: HIGH"
    .balign 32
    .asciz "  BULB TEST: OFF"
    .balign 32
    .asciz "  BULB TEST: ON"
    .balign 32
    .asciz "  B Confirm: press R"
    .balign 32
    .asciz "  RAW filter: Pending"
    .balign 32
    .asciz "ASTRO B TEST - L THEN MENU"
    .balign 32
    .asciz "ASTRO MED - L THEN MENU"
    .balign 32
    .asciz "ASTRO HIGH - L THEN MENU"
    .balign 32
    .asciz "ASTRO UI MED - L THEN MENU"
    .balign 32
    .asciz "ASTRO UI HIGH - L THEN MENU"
    .balign 32
    .asciz "ASTRO ERROR - POWER OFF"
    .balign 32
    .asciz "  B Confirm: READY"
    .balign 32
.size e24_text,.-e24_text
.section .note.GNU-stack,"",%progbits
