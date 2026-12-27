.syntax unified
.arm
.global e12_return_gate
.type e12_return_gate,%function
e12_return_gate:
    mov r4,r0
    mov r7,#20
    svc #0
    mov r1,#19
    mov r7,#37
    svc #0
.global e12_return_stopped
e12_return_stopped:
    mov r0,#92
    mov r7,#1
    svc #0
1:  b 1b
.size e12_return_gate,.-e12_return_gate
.section .note.GNU-stack,"",%progbits
