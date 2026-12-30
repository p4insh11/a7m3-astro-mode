.syntax unified
.arm
.global _start
.type _start,%function
_start:
    mov r11,#0
    mov lr,#0
    ldr r1,[sp],#4
    mov r2,sp
    push {r2}
    push {r0}
    ldr r12,=empty_init
    push {r12}
    ldr r0,=main
    ldr r3,=empty_init
    bl __libc_start_main
    mov r0,#127
    mov r7,#1
    svc #0
1:  b 1b
.size _start,.-_start
.type empty_init,%function
empty_init:
    bx lr
.section .note.GNU-stack,"",%progbits
