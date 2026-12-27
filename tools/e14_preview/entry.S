.syntax unified
.arm
.section .text.e14blob,"ax",%progbits
.balign 4
.global e14_blob_start,e14_blob_params
e14_blob_start:
    push {r4-r8,lr}
    mov r4,r0
    adr r5,e14_blob_params
    ldr r12,[r5,#4]
    blx r12
    push {r0-r3,r12,lr}
    mov r0,r4
    mov r1,r5
    bl e14_preview
    pop {r0-r3,r12,lr}
    pop {r4-r8,pc}
.balign 4
e14_blob_params:
    .space 36
.section .note.GNU-stack,"",%progbits
