# A7R3 and A7R2 historical static reference
Source repo cloned by user, HEAD 1709ae76035cebea768e862f8745dee37fcf5da5. Reference: src/kmod/a7r3_bulb14_data.h (A7R3 3.10).
This is read-only static analysis; no firmware output, no runtime writes, no ARW test.
- R3 reference: 96-byte original Thumb sequence at 0x6390bafe (file offset 0x345afe), original and patch arrays supplied by repo. Patch changes six halfwords (nine changed byte values). Code redirects branches, changes conditional jump, and switches the final guard from a byte at context+0x7f6 to a word at context+0x1b8. Project documents 14-bit BULB and fallback to 12-bit with LENR on. Independent meaning of individual fields not yet established.
- R2 4.01 stock: homolog routine entry at 0x4388c628; matching map starts at 0x4388c68e; compare/move sequence selects identical pairs 0x0b->0x37, 0x4e->0x50, 0x35->0x38, 0x4f->0x51. Context offset for mode 0x4e0 (M3/R3 0x4f4). R2 has distinct guard/control logic from 0x4388c638 onward; mode value helper 0x43ba066a. R2 must be independently analyzed rather than porting R3 bytes verbatim.
- Both candidate blocks are for capture-mode remapping; not proven independent ADC timing or full RAW bypass. Need sensor readout evidence and controlled same-exposure uncompressed ARW histogram/quantization and LENR tests.
- No Star Eater or interval-AE bug patch implied by these findings.
