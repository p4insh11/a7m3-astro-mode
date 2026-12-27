.syntax unified
.arm
.section .text.e19blob,"ax",%progbits
.balign 4
.global e19_blob_start,e19_blob_params
e19_blob_start:
    push {r0-r3,r12,lr}
    adr r2,e19_blob_params
    bl e19_preview
    pop {r0-r3,r12,lr}
    ldr pc,e19_blob_params+4
.balign 4
e19_blob_params:
    .space 36
.section .note.GNU-stack,"",%progbits
