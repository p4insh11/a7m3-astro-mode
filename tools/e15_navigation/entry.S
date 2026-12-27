.syntax unified
.arm
.section .text.e15blob,"ax",%progbits
.balign 4
.global e15_blob_start,e15_blob_params
e15_blob_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e15_blob_params
    ldr r12,[r5,#4]
    blx r12
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e15_preview
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
e15_blob_params:
    .space 36
.section .note.GNU-stack,"",%progbits
