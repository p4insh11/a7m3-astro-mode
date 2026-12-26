/* ARM Linux 3.0 exception table format checked against stock scsi_mod.ko.
 * One STRB, no byte-wise writing; fault fixup returns -EFAULT.
 */
.syntax unified
.arm
.text
.align 2
.global guarded_store8
.type guarded_store8,%function
guarded_store8:
1:  strb r1,[r0]
    mov r0,#0
    bx lr
.size guarded_store8, .-guarded_store8
.section .fixup,"ax",%progbits
.align 2
2:  mvn r0,#13
    bx lr
.section __ex_table,"a",%progbits
.align 2
.word 1b,2b
.section .note.GNU-stack,"",%progbits
