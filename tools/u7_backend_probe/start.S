.syntax unified
.arm
.global _start
.type _start,%function
_start:
    mov r0,sp
    bl main_entry
    mov r7,#1
    svc #0
1:  b 1b
.global sys3
.type sys3,%function
sys3:
    push {r7,lr}
    mov r7,r0
    mov r0,r1
    mov r1,r2
    mov r2,r3
    svc #0
    pop {r7,pc}
.section .note.GNU-stack,"",%progbits
