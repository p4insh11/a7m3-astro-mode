.syntax unified
.arm
.section .text.e25blob,"ax",%progbits
.balign 4
.global e25_blob_start,e25_blob_params,e25_render_start,e25_close_start
e25_blob_start:
    push {r0-r3,r12,lr}
    adr r2,e25_blob_params
    bl e25_event
    cmp r0,#0
    pop {r0-r3,r12,lr}
    bxne lr
    ldr pc,e25_blob_params+4
.balign 4
e25_close_start:
    push {r4-r6,lr}
    adr r4,e25_blob_params
    ldr r5,[r4,#52]
    mov r6,#1
    str r6,[r5]
    dmb ish
    push {r0-r3,r12,lr}
    mov r1,r4
    bl e25_close_pre
    cmp r0,#0
    pop {r0-r3,r12,lr}
    bne .Lclose_cancel
    mov r6,#2
    str r6,[r5]
    dmb ish
    ldr r12,[r4,#48]
    blx r12
    mov r6,#3
    dmb ish
    str r6,[r5]
    pop {r4-r6,pc}
.Lclose_cancel:
    mov r6,#4
    str r6,[r5]
    pop {r4-r6,pc}
.balign 4
e25_render_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e25_blob_params
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e25_render_pre
    mov r6,r0
    pop {r0-r3,r12,lr}
    ldr r12,[r5,#36]
    blx r12
    cmp r6,#0
    popeq {r4-r8,pc}
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e25_render
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
.macro MGR_WRAP name,target
.global \name
\name:
    push {r4,lr}
    adr r3,e25_blob_params
    bl \target
    pop {r4,pc}
.balign 4
.endm
MGR_WRAP e25_mgr_get_entry,e25_mgr_get
MGR_WRAP e25_mgr_disable_entry,e25_mgr_disable
MGR_WRAP e25_mgr_valdisable_entry,e25_mgr_valdisable
MGR_WRAP e25_mgr_set_entry,e25_mgr_set
MGR_WRAP e25_mgr_exec_entry,e25_mgr_exec
.balign 4
e25_blob_params:
    .space 56
.global e25_blob_params_end
e25_blob_params_end:
/* Preserve the two engine ABIs, passing the channel in r2. */
.global e25_label_entry,e25_sprite_entry
e25_label_entry:
    mov r2,#0
    b .Ltext_entry
e25_sprite_entry:
    mov r2,#1
.Ltext_entry:
    adr r3,e25_blob_params
    b e25_engine_text
.global e25_text
.hidden e25_text
.type e25_text,%function
e25_text:
    adr r1,.Lstrings
    ldrb r2,[r1,r0]
    add r0,r1,r2
    bx lr
.balign 4
.Lstrings:
    .byte .Ls0-.Lstrings,.Ls1-.Lstrings,.Ls2-.Lstrings,.Ls3-.Lstrings
.Ls0: .asciz "Astro Mode"
.Ls1: .asciz "14-bit Bulb"
.Ls2: .asciz "OFF"
.Ls3: .asciz "ON"
.size e25_text,.-e25_text
.section .note.GNU-stack,"",%progbits
