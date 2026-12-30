# S4 — upstream RAW bypass (a7R3 PR #37 / star-divine) and A7M3 4.03 offline comparison

Date: 2026-12-30. Offline static analysis and documentation only. No camera connected, no device ELF generated, no device operation, no Flash or persistent setting write. Independent of R4 BULB14.

Input firmware: user-dumped A7M3 4.03 `av-cam.bin` (18,449,784 bytes), SHA256 `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`, linked base `0x635c6000`, end VA `0x6475e578`. All VAs below are linked VAs in this exact image. `physical address = VA - 0x60000000`; `file offset = VA - 0x635c6000`. Static file values are zero for BSS/runtime-initialized data; live values still require a read-only runtime probe.

## 1. Upstream status recorded 2026-12-30

- Upstream repository: `Kevin2651486613/a7r3-ram-extension-menu`.
  - `origin/main` is `93e65c89f48c179dfb88d84834ddd316a4c7d3d0` (v3.6.0, tag points to `desktop-preview-0.1.8`).
  - PR #37 is **Open**, based on current main; local ref `pr37` is `53dcd7bdd912088a2ee549ed02169f4854ca5737` ("docs(raw-ov): the shading rings are 16-sided polygons" is its tip).
  - PR #37 adds the "RAW correction bypass" page-4 menu row, five single-item switches plus "Bypass all RAW (astro)". No `.text` patch, no T table edit, no `CamShadow`/backup-record edit; writes are one data byte per override in Liro RTOS `av-cam.bin` (base `0x635c6000`, physical = VA − `0x60000000`). Power-off restores stock. Kernel interface is control word `0x7E66` (`QUERY 0x100`, `CHECK 0x101`, `APPLY 0x200|mask`, `RESTORE 0x300|bits`); 17 firmware anchors + 11 run-time guards + `stop_machine()` + cache maintenance + read-back rollback.
  - Documentation: `docs/RAW_BYPASS_EN.md`, plus section 23 of `docs/ARCHITECTURE.md` and section 19 of `docs/FIRMWARE_OFFSETS_V310.md` reviewed from the `pr37` ref.
- Reference PoC: `jimtjames/star-divine`, local copy `/Users/penn/Documents/Codex/2026-12-25/new-chat/star-divine-ref`, `main` = `dbc827371033112a33a50bb080bf726ab0769f7b5e02058bc840b77e58ccfe5c` (2026-12-29). It is an independent USB/service-mode PoC for **A7R III 3.10 only**; writes the same five bytes through Sony service mode, with SHA-256 checks of 21 memory blocks, max 10 write packets, read-back and no automatic retry. Its README warns that service login itself rewrites `/setting/.hasp` (and may rewrite `/setting/.etools`), that it leaves PDAF-pixel and defective-pixel interpolation enabled, and that BULB/LENR RAWs are reduced to 12-bit. It has not been independently verified by this repository; do not port its addresses or USB method to another model/version.
- Upstream R3 3.10 five-byte table (R3 VAs, for reference only):

| Bit | Name | R3 VA | Stock | Bypass | Meaning in R3 firmware |
|---|---|---|---|---:|---|
| 0x01 | PGA | `0x646435f5` | `0x00` | `0x10` | high byte of gain halfword `0x646435f4`: 0 = stock 133/128, `0x1000` = unity |
| 0x02 | Lim28 | `0x6466167b` | `0x00` | `0x01` | option block +1: skip spatial clamp (Star Eater) |
| 0x04 | SHD | `0x6466167d` | `0x00` | `0x01` | option block +3: skip lens shading |
| 0x08 | LGA | `0x6466167a` | `0x00` | `0x01` | option block +0: skip left/right gain |
| 0x10 | MXCM | `0x6435778c` | `0x14` | `0x00` | PDAF crosstalk descriptor mode count; 0 = no mode matches |

- R3 option block is source `0x6466167a` (8 bytes, GOT slot `0x6472ea00`) copied per job to `0x6466166b` (slot `0x6472c804`); +0 LGA, +1 Lim28, +3 SHD. R3 warns: only `0` and `1` are safe for Lim28/SHD; SHD = 2 forces lens correction on; Lim28 = `0x10`/`0x20` makes firmware write uninitialized stack data to registers; never write the MXCM backup record `0x3014d` (memory `0x64338800`), and do not patch table T or other Backup records because CamShadow can write them back to Flash. PGA bypass can move white level from 16383 to ~16223..16383 (pink/magenta highlights -> set white level ~16200 at ISO 640). Live-view uses some of the same switches; settings reset at power-off; status is read from RAM, not remembered.

## 2. A7M3 4.03 static comparison

The M3 4.03 image is structurally very close to the R3 3.10 code: several R3 PR #37 code anchors match M3 byte-for-byte at shifted addresses. The M3 equivalent of the R3 option block is at `0x64689dc6` (source) / `0x64689db7` (per-job copy); the GOT base in M3 is `0x647538b4`.

### 2.1 Option block (LGA/Lim28/SHD shared block)

| Item | M3 VA | Physical | File offset | Evidence |
|---|---:|---:|---:|---|
| option source block base (+0 LGA) | `0x64689dc6` | `0x04689dc6` | `0x010c3dc6` | Static: GOT slot `0x64758100` contains `0x64689dc6`; source pointer slot offset `0x484c` used at `0x639a9468` (`ldr`, then `ldrb [ptr]`). Static bytes zero. |
| option per-job copy base | `0x64689db7` | `0x04689db7` | `0x010c3db7` | Static: GOT slot `0x64758c00` contains `0x64689db7`; copied from source by `0x639c99e0` (`memcpy(dest=[slot], src=arg, 8)`). Static bytes zero. |
| source +1 (Lim28) | `0x64689dc7` | `0x04689dc7` | `0x010c3dc7` | Static: Lim28 read function passes copy+1; same offset layout as R3 +0/+1/+3. |
| source +3 (SHD) | `0x64689dc9` | `0x04689dc9` | `0x010c3dc9` | Static: SHD read function passes copy+3; same offset layout. |
| per-job copy +1 / +3 | `0x64689db8` / `0x64689dba` | — | `0x010c3db8` / `0x010c3dba` | Static: constructed by the copy function from source. |

M3 option writers/callers:
- `0x639c99e0` (`08 b5 01 46 03 4b 04 4a 7b 44 98 58 08 22 ...`): copies 8 bytes from its argument to `[0x64758c00]` (copy block), called at `0x6399378c`.
- `0x639a9468`: reads the **source** byte +0 (LGA option) and branches on nonzero (`cbz`). Source slot `0x64758100` is otherwise read-only in our scan.
- Debug command handlers `S_LGA_ONOFF` (`0x63ae0da0` -> log string `0x63f7a179`), `S_LIM28_ONOFF` (`0x63ae0dc8` -> `0x63f7a18a`), `S_SHD_ONOFF` (`0x63ae0e18` -> `0x63f7a1ae`) only write request-context bytes (`+0x1b4`, `+0x1b5`, `+0x19a`) and set command type (`0xfa`/`0xf8`/`0x9c`). They are not a safe/direct route to the option block; do not invoke undocumented debug commands.

### 2.2 Lim28 (spatial clamp / Star Eater) — strongest homology

| Item | M3 VA / pointer | Evidence |
|---|---|---|
| R3 anchor-matching read function `0x639bb290` | `0x639ca724` | Static: 16-byte exact match `2d e9 f0 47 01 f5 90 47 12 4b 06 46 df f8 48 c0`; loads copy pointer from GOT slot `0x64758c00`, adds 1 (`0x64689db8`), tail-calls `0x639cd130` or `0x639ccce8` depending on context fields. Called 10 times from `0x639ca950..0x639cae6c`. |
| request builder | `0x639cd130` / `0x639ccce8` -> `0x639cb4b8` | Static: both tail paths call `0x639cb4b8`; at `0x639cb4c0` it executes `ldrb r3,[r3]` (the copy+1 option byte) and stores it to request `+0x34`. |
| on/off resolver | `0x639cbd20` | Static: reads `[req+0x34] & 0x0f`; low nibble `1` returns `0` (forced OFF/bypass), `2` returns `1` (forced ON); low nibble `0` falls into the normal exposure-config lookup at `0x639cbd3c..0x639cbec8`. This is the R3-safe `0x00 -> 0x01` behavior. |
| config selector | `0x639cb778` `CalcLim28OnOff` | Static: high nibble of `[req+0x34]` is a separate override (1/2 shortcut paths that leave other request fields uninitialized — consistent with R3's warning that `0x10`/`0x20` are unsafe). Normal high nibble 0 calls `0x639cbd20`/`0x639cbedc`. |
| hardware threshold writer | `0x639cb874` `SetLim28` | Static: builds two bytes and calls `0x63cd86b2`; updates DFE state fields at `+0x2f80`/`+0x2f00`. |
| Srsw parameter builder | `0x639cc8b4` `CalcSrswParamSync` (helper `0x639cc36c`) | Static: reads `[req+0x34]` high nibble; builds the Srsw parameter block and mode from exposure/context, table T fields and `MovMode`. |
| table T shadow | `0x646233a6` (slot `0x64755088`, GOT offset `0x17d4`) | Static: code at `0x639cbd20` reads halfword bands at `+0x30/+0x32`, thresholds at `+0x1d0..+0x1ec`, short config bytes at `+0x75..+0x77`, long config bytes at `+0x7d..+0x7f` — exactly the R3 table T offsets. Static file is zero (runtime-loaded; pointer also appears in the backup-shadow pointer list at `0x647080a8`). **Do not patch T.** |
| DFE ImgSrsw register wrappers | `0x637ae058` (`+0xa5f04`), `0x637ae068` (`+0xa5f08`), `0x637ae078` (`+0xa5f0c`), `0x637ae088` (`+0xa5f10`), `0x637ae0a8` (`+0xa5f14`), `0x637ae0b4` (`+0xa5f18`), `0x637ae0c0` (`+0xa5f1c`) | Static: wrappers write DFE offsets `0xa5f04..0xa5f1c` on the DFE base; RTTI/log strings include `DfeCore::ImgSrswSetter` (`0x63efed24`), `SetLim28`, `calcLim28RegParam`, `CalcSrswParamSync`, and `Srsw Parameter required` (`0x63efd4a4`). A literal for the R3-documented `+0xa5f00` enable byte was not directly located in M3 (see missing evidence). |

Conclusion for Lim28: M3 has a homologous option block byte at source `0x64689dc7` (per-job copy `0x64689db8`). The code treats stock `0x00` as normal and low-nibble `0x01` as forced-off (`0x639cbd20` returns 0), while `0x10`/`0x20` correspond to the dangerous high-nibble shortcut paths. Evidence level: **static code/data homology confirmed** (byte location, copy path, low-nibble semantics, table T layout and DFE Srsw block); the actual pixel effect and hardware `+0xa5f00` enable write are **inferred, not device-tested**. This is the most direct M3 counterpart of the upstream Star Eater bypass.

### 2.3 PGA (133/128 gain)

| Item | M3 VA / pointer | Evidence |
|---|---|---|
| gain halfword | `0x64645bbc` (high byte `0x64645bbd`) | Static: R3 anchor `0x63bce5c4` (PGA_READ, 16 bytes) matches M3 `0x63bf2000` exactly (`18 bf 1f 46 54 4b 5a f8 03 30 67 82 1b 88 00 2b`). Shift `+0x23a3c` also maps R3 GOT-offset literal anchor `0x63bce71c` (`0x6688`) to M3 `0x63bf2158` (`0x66cc`); M3 GOT slot `0x64759f80` contains `0x64645bbc`; the code loads the halfword and, if nonzero, overrides the computed gain (`movne r5,r3`, stored at job struct `+0x14`). Static halfword is zero. |
| second gain halfword (not the upstream target) | `0x64645bc4` (high `0x64645bc5`) | Static: adjacent load uses GOT slot `0x64755d14` -> `0x64645bc4`, same override pattern (`movne r7,r3`). Both halfwords appear in a data pointer table at `0x64740ed8..0x64740ee4`; do not touch the wrong one. |
| DFE wrappers | ImgPga `+0xa5c04` (`0x637ade74`), `+0xa5c08` (`0x637ade84`), `+0xa5c10` (`0x637ade94`); IfmtPga `+0xa3c04/+0xa3c08/+0xa3c10` (`0x637ad6bc..`) | Static: M3 has the same separate ImgPga/IfmtPga split; upstream leaves IfmtPga untouched. |

Conclusion for PGA: M3 candidate is high byte `0x64645bbd`: `0x00 -> 0x10` (making the halfword `0x1000` = unity), structurally matching R3. Evidence: **static confirmed location and semantics**; byte effect not device-tested. Guard both halfwords' surrounding bytes and only this high byte.

### 2.4 SHD (lens shading)

| Item | M3 VA / pointer | Evidence |
|---|---|---|
| SHD read function (R3 anchor `0x639ba5d0`) | `0x639c9a64` | Static: 16-byte exact match `05 4b 0a 46 10 b5 7b 44 04 4c 01 21 1b 59 03 33`; loads copy pointer from slot `0x64758c00`, adds 3 (`0x64689dba`), tail-calls `0x639b6550`. |
| SHD job/param builder | `0x639b6550` -> `0x63d4ab14` -> `0x639b15a0` | Static: `0x639b15a0` receives the option pointer in r7; at `0x639b1872` it does `ldrb r3,[r7]` and stores the raw byte to job-struct offset `+0x74` (`0x639b1874`), propagating it into SHD processing. |
| DFE ImgShd register wrappers | `+0xa5504..+0xa57ac` (wrapper code `0x637adedc..0x637ae048`; literals at `0x637aded8..0x637ae044`) | Static: M3 contains the homologous ImgShd register block and RTTI `DfeCore::ImgShdSetter` (`0x63efed65`); logs `SHD::job_YC_CalcParam`, `SHD ON [%x]`, etc. |

Conclusion for SHD: candidate is source byte `0x64689dc9`: `0x00 -> 0x01` (per-job copy `0x64689dba`) as in R3. Evidence: **static strong homology** (exact code anchor, copy+3, option byte stored into SHD job struct, DFE block present); exact downstream mode interpretation of 0/1/2 not fully traced and is **inferred**. R3 warns value 2 forces lens correction on; do not use 2.

### 2.5 LGA (left/right half gain) — byte location clear, value semantics need care

| Item | M3 VA / pointer | Evidence |
|---|---|---|
| LGA read function (R3 anchor `0x639ba568`) | `0x639c99fc` | Static: `03 4b 08 46 03 4a 7b 44 99 58 7e f3 31 bf` (same instruction pattern as R3 LGA_READ; tail branch encoding differs). Loads copy pointer from slot `0x64758c00` (copy base `0x64689db7`) and tail-calls `0x63d4886c`. |
| LGA setter | `0x63d4886c` | Static: at `0x63d4887c` it reads `ldrb r3,[r5]` (the copy+0 option byte). It maps option values **0 and 1 both to 0**, value **2 to 1** (other values leave default 0), stores that in struct field 0, and later passes field 0 to `0x63ceac32` -> `0x63ceabb6`, which writes bit 0 of DFE offset `+0xa3e00` (`0x63ceabb6 + 0xa2000 + 0x1e00`). |
| source +0 alternate consumer | `0x639a93f2` at `0x639a9468` | Static: reads source byte +0 via slot `0x64758100`; if nonzero it overwrites param bytes 0..5 from record fields `+0x68..+0x6d` instead of the normal `+0x30..` fields. |
| DFE IfmtLga wrappers | `+0xa3e04..+0xa3e14` wrapper code `0x637ad02c..0x637ad05c` (literals `0x637ad028..0x637ad058`); `+0xa3e00` bit0 via `0x63ceabb6` | Static: RTTI `DfeCore::IfmtLgaSetter` (`0x63efec21`). |

Conclusion for LGA: the option block byte location is homologous (source +0 = `0x64689dc6`, copy +0 = `0x64689db7`), but **M3's per-job LGA consumer treats 0 and 1 identically** (`0x63d4886c`), unlike the simple R3 "stock 0 / bypass 1" statement; a separate source-byte consumer `0x639a93f2` branches on nonzero. Therefore do not assume `0x01` skips LGA on M3 without a dedicated check/emulation or runtime A/B; do not write `0x02` speculatively. Evidence: **byte location static confirmed; value/behavior semantics unresolved**.

### 2.6 MXCM (PDAF crosstalk)

| Item | M3 VA / pointer | Evidence |
|---|---|---|
| descriptor VA | `0x64359fc0` (physical `0x04359fc0`, file offset `0x00d93fc0`) | Static: selector `0x6399dbe8` loads this VA via literal `0x6399dd38` (`0x009bc3be`) and stores it as descriptor pointer (`str r4,[r2,#8]`); initializer `0x6399e258` passes this VA to constructor `0x6396bfa0`. Static image is all zero (runtime-built BSS). |
| descriptor constructor | `0x6396bfa0` (`14 23 03 70 11 3b 43 70 83 70 0b 4b ...`) | Static: writes mode count `0x14` to `[0]`, `0x03` to `[1]` and `[2]`, leaves `[3]=0`, then writes 7 table pointers at `[4..0x1c]`: `0x63f26942` (+4), `0x63f2696a` (+8), `0x63f26956` (+0xc), `0x63e3004c` (+0x10), `0x63e2fe54` (+0x14), `0x63e301fc` (+0x18), `0x63e30004` (+0x1c). Expected runtime tail bytes (offsets 1..31): `03 03 00` + those 7 little-endian pointers. |
| selector | `0x6399dbe8` | Static: reads descriptor byte `[0]` (mode count) and compares with selected mode index; count 0 makes `cmp/count <= index` skip mode lookup (no mode matches). It also reads backup-record force switch `[record+0x90]`; M3 record pointer is `0x6433b040` (slot `0x6475e440`; force switch `0x6433b0d0`, static 0). **Never write the record or force switch.** |
| DFE ImgMxcm wrappers | `+0xa5290` bits 0/4/15.. (`0x637ade34`, `0x637ade44`, `0x637ade54`), `+0xa52ac` (`0x637ade64`) | Static: matches R3's documented MXCM bypass bit `+0xa5290` bit 4 and RTTI `DfeCore::ImgMxcmSetter` (`0x63efece3`), error string `Mxcm Parameter required` (`0x63efd4e9`). |

Conclusion for MXCM: candidate is descriptor first byte `0x64359fc0`: `0x14 -> 0x00`; evidence **static confirmed location and selector semantics**; the descriptor is runtime-built, so a future patch must verify the full 31-byte tail against the constructor output (not just the count byte, otherwise an unbuilt zero descriptor would look like bypass) and must run only after initialization. Do not write `0x6433b040` backup record or `+0x90` force switch.

## 3. Relation to earlier A7M3 S0–S3 work

- S0/S1/S2 localized a different block of candidate paths:
  - `Stage_BFNR` `0x639000d0`; `LongExpDefectCorr` dispatch/merge `0x63902d24` (mode ctx `+0x814`); `DfeRawTransSnrBranch` `0x6390a0a0`; `LoadLongExpDefCorData` `0x6390a240`.
  - threshold getters A/B/C (`0x637b5208`, `0x637b522c`, `0x637b56f8`) and their blocks; S2/S3 focused on DFENR predicate `IsDfeNrDisabled` `0x639a2f48` reading global `0x6433f8e0` + `0x1434` (`0x64340d14`).
  - S3 overrode `0x64340d14` `00 -> 10` in RAM and restored it; all 24 S3 RAWs retained the color-neighbor clipping fingerprint (4s/30s ~99% equality to cross-green 8 max).
- The upstream-style Lim28 path (`0x639ca724`, `0x639cb4b8`, `0x639cbd20`, `0x639cb778`, `0x639cb874`, `0x639cc8b4`, table T `0x646233a6`, DFE ImgSrsw) is **separate** from the BFNR/LongExpDefectCorr/DFENR code cluster and from S3 byte `0x64340d14`. S3 did not change copy+1 `0x64689db8`, source+1 `0x64689dc7`, table T, or the Srsw config path. This is consistent with S3's negative RAW result: the DFENR predicate path is not the option-block Lim28 gate.
- The S1 threshold C (`0x6404d560` block, backing field `0x6404d56e`, static zero, live `0x1000` in S2) is also a different block from table T (`0x646233a6`). M3 table T matches R3's documented offsets and has the three ISO-band short/long configuration fields, but its runtime values are not present in the static file.
- S0's conclusion that defect-correction mode 0 is not a blanket disable remains unchanged; none of the upstream 5 bytes touch BFNR/LongExpDefectCorr mode dispatch.

## 4. Flash / CamShadow risk (redline remains "do not write Flash")

- M3 4.03 contains CamShadow/Backup infrastructure: strings `CamShadowWriteBackupAll`, `CamShadowReadBackup`, `CamShadowWriteAdjData`, `CamShadowWriteBackup`, `Backup_write(...)` around `0x63f1b1df..0x63f1b5c6` and `0x63f24660..0x63f24841`; backup record IDs such as `0x30070`, `0x30132`, `0x30145`, `0x30071`, `0x3006d`, `0x3014d` appear in the data region around `0x64707a00..0x64707eb4`.
- A 32-bit pointer list at `0x64707ec8` (slot `0x6475dfd0`) contains likely Backup/CamShadow shadow record bases. It includes:
  - `0x646233a6` (Lim28 table T shadow; entry at `0x647080a8`),
  - `0x6433b040` (MXCM backup record; entry at `0x64708144`; force switch `+0x90` = `0x6433b0d0`),
  - `0x6433f8e0` (DFENR/base used by S3; entry at `0x647080c8`).
  These are the records upstream explicitly warns against patching. Never write T, `0x6433b040`, `0x6433b0d0`, or the DFENR shadow base/byte.
- By contrast, the five candidate target bytes are in ordinary BSS/runtime structures and do **not** appear in the `0x64707ec8` pointer list:
  - option source/copy `0x64689dc6` / `0x64689db7` (static zeros),
  - PGA gain halfword `0x64645bbc` (static zero; computed/filled at runtime),
  - MXCM descriptor `0x64359fc0` (static zero; runtime constructor).
- Residual static uncertainty: M3 has a separate pointer table at `0x64710c54` (referenced from `0x639cd9b6` via slot `0x64753d60`, with a 256-byte input) that contains pointers to `0x64689dc6`, `0x64689dc7`, `0x64689dc9` and neighboring BSS bytes; its runtime purpose was not resolved. The source option block is BSS and its runtime stock values are not verified (static zeros only). Therefore a strict guarded RAM-only implementation is required: read live bytes, require exact stock values and neighboring bytes, never touch T/backup/force-switch, never write persistent config, keep writes ephemeral (power-off resets), and abort on any unexpected readback/guard mismatch. Also note S3's synchronization caveat: Linux `stop_machine()` does not pause the independent RTOS; camera must be idle and cache visibility to RTOS is not independently proven by Linux read-back.
- Debug commands (`S_LGA_ONOFF`, `S_LIM28_ONOFF`, `S_SHD_ONOFF`) are not an approved interface; they only set request-context fields and command type, and invoking undocumented debug commands is out of scope (same caution as S2).

## 5. Proposed minimal, reversible A7M3 4.03 RAM A/B plan (next stage; not executed here)

Initial stage is report/host-side analysis only; do not generate a device ELF in S4. If a device session is approved later:

### Stage 0 — read-only preflight (no writes)
1. Verify exact image SHA-256 `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`; cold boot stock; camera idle; R4 BULB14 OFF.
2. Read-only snapshots: option source and copy 8 bytes (`0x64689dc6`, `0x64689db7`); PGA halfwords and neighbors (`0x64645bb8..0x64645bcf`); MXCM descriptor `0x64359fc0..0x64359fe0`; backup force switch `0x6433b0d0`; S3 byte `0x64340d14`; table T pointer `0x64755088` and read-only T fields if desired. Confirm stock values (expected option block zeros, PGA halfwords zero, descriptor mode count `0x14` and tail matching constructor, force switch 0, S3 byte 0).
3. Verify code signatures at `0x639c99e0`, `0x639ca724`, `0x639c9a64`, `0x639c99fc`, `0x639cb4b8`, `0x639cbd20`, `0x639cb778`, `0x639cb874`, `0x639cc8b4`, `0x63bf2000`, `0x6396bfa0`, `0x6399dbe8`, and GOT slot values `0x64758100`, `0x64758c00`, `0x64759f80`, `0x64755088`, `0x6475e440`. If any mismatch, write nothing.

### Stage 1 — minimum one-byte Lim28 A/B
- Change only source option byte `0x64689dc7` (`+1`): `0x00 -> 0x01`; leave PGA/SHD/LGA/MXCM untouched and S3 byte `0x64340d14` at stock `0x00`.
- Guards before write: exact code signatures above; source/copy surrounding bytes expected zero; target byte exactly `0x00`; copy/source pointers exact; force switch `0x6433b0d0 == 0`; descriptor/T pointers unchanged; target write inside `stop_machine()` with DSB + D-cache clean/invalidate + read-back; on any unexpected value refuse further writes and restore `0x00`. Do not write `.text`, T, or any backup record. Verify option source byte after captures and restore to `0x00` (and verify copy returns to stock on next job/power cycle).
- Optionally later separate single-byte stages: PGA `0x64645bbd` `0x00 -> 0x10`; MXCM `0x64359fc0` `0x14 -> 0x00` only with full tail guard. Defer SHD and LGA until their M3 value semantics are resolved (LGA in particular: do not blindly write `0x02`).

### Stage 2 — capture and analysis matrix
- Fixed setup: ISO 100 (or fixed ISO), uncompressed 14-bit RAW, LENR off, R4 off, fixed temperature; exposures 3.2s, 4s, 30s (BULB kept separate because 12-bit), >=8 dark frames per group/state, tracked real star field with repeated exposures, matched flats.
- Quantitative checks (reuse S1/S3 methodology): same-phase 4/8 neighbor max equality/above-max; cross-green 8 (and 12 if needed) for green; full-interior mosaic and fixed ROIs; black/white levels, dimensions, mod-4 code counts and bit-depth tags; plus FFT/noise spectrum, neighbor correlation, PSF/star photometry and hot-pixel counts. Compare stock ON/OFF matched controls and compare with S3 groups.
- Acceptance: Lim28 ON should lower the 4s/30s cross-green equal-max percentage from ~99% toward the short-exposure stock baseline (~0.3–1%) and recover single-pixel stars/hot pixels, with unchanged precision/black levels/calibration; a null result would mean the override did not reach the RTOS-consumed state or another gate remains. Do not treat hot pixels alone as proof; use genuine stars/flats and matched controls.

### Missing evidence / risks
- No live runtime values, no device test, no hardware/emulator verification of the M3 DFE `+0xa5f00` enable write (literal not directly located; M3 wrappers cover `+0xa5f04..+0xa5f1c`).
- Table T runtime contents and the exact M3 short/long exposure threshold behavior are not verified (static zeros; R3 documents 4s threshold).
- SHD/LGA value semantics are not fully resolved; LGA's M3 per-job setter maps 0 and 1 identically, so upstream's `0x01` claim is not proven on M3.
- MXCM descriptor tail must be built at runtime and matched; static image is zero. Backup record/force switch guard must be exact.
- Static analysis cannot prove absence of every write-back/CamShadow path; option source bytes appear in a separate unresolved data table; maintain strict read-only probe, no persistent writes, no Flash, and abort on guard failure.
- RTOS/cache coherency and multi-core safety remain as noted in S3; do not assume Linux `stop_machine()` alone is sufficient.

## Reproduction (host side only)
- Use the exact SHA-gated image; Capstone 5.x can be installed to `/tmp` if needed. All addresses in this report are derived from the linked image base `0x635c6000` and the anchors listed above; no firmware or RAW files were uploaded or packaged.
- Upstream references were read locally with `git -C ... show pr37:docs/RAW_BYPASS_EN.md`, `git -C ... show pr37:src/kmod/a7r3_raw_ov_data.h`, and `git -C ... diff origin/main pr37`.
