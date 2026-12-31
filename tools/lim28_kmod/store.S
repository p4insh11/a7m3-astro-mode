/* ARM Linux 3.0 exception table format checked against stock scsi_mod.ko.
 * One single-byte STRB: the target 0x64689e01 is byte-aligned and ARM byte
 * accesses never need a read-modify-write. Adjacent bytes at 0x64689e00
 * (LGA source) and 0x64689e03 (SHD source) are left untouched. Fault fixup
 * returns -EFAULT. No halfword/word or byte-wise RMW write is used.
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
