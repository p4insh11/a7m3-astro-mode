# S2 — candidate narrowing, live evidence gate
Date: 2026-12-26. A7M3 4.03 stock av-cam.bin SHA256 e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7.
No connected camera, no RTOS or flash write. Independent of R4 BULB14.

## 1. Eliminate unrelated A/B branches
A at 0x63906ba4 writes ctx+0x6740; its nearby PIC log resolves to "ImagerSleep not available on BOL2G. force replace DISABLE" at 0x63f1446f. B at 0x639099c2 writes ctx+0x6745 and subsequently calls 0x63becadc (PowerSaveOn) at 0x639099fa and 0x63becb28 (PowerSaveOff) at 0x63909a58. Both helpers have explicit CaptureSetPowerSaveOn/Off logs and set an imager power state through 0x63ceca6e. These are not appropriate Star Eater targets; don't change those thresholds. They may matter for future exposure timing/power studies but no causal link to the timelapse metering bug is established.

C remains a long-exposure defect correction candidate. 0x63902d24 checks ctx+0x814==1, then merges and dispatches SA correction via 0x637b97cc. The SA parameter worker constructs a defect data buffer with coordinate/end-marker behavior and appears to use a defect/address list. This does not prove on-the-fly neighborhood-max filtering. The C selector calls an imager parameter getter over a runtime-initialized block. Registration candidate: 0x637b4f40 -> 0x637ae988, passes paired key and destination arrays at 0x646f1e08 and 0x646f1e70; C's block 0x6404d560 corresponds to key 0x00bc0005. Key format/source and actual live field value not decoded. The on-disk zeros do not imply C=0 in running camera.

## 2. DFENR override: strong but not causal yet
Anchor "IsDfeNrDisabled: DfeNrOnOff" (PIC ref 0x639a2f74) identifies routine 0x639a2f48. It reads a global pointer via slot 0x6475a59c -> 0x6433f8e0, then byte at +0x1434 (0x64340d14), high nibble:
- 1 -> returns 1 (disabled path).
- 2 -> returns 0 (non-disabled path).
- otherwise -> branches on the supplied byte: 0/1 returns 1, 2 returns 0, other values log an error and return 1.
Caller 0x63d49cba calls predicate at 0x63d49cc2; when true, tail calls 0x63d49b20 with r0=4, otherwise 0x639a4ea0. Both are full parameter paths, not a safe early-success shortcut. Static image byte is zero. Need verify live value and downstream actual capture effects before any write.
Separate native debug-command anchor S_DFENR_ONOFF (handler 0x63ae0b74) writes a byte to request-context+0x1b7 and sets command type 0xf5. Similarly S_CAMNR_ONOFF at 0x63ae0b4c writes request-context+0x1b8. These are not proven to update the same global override byte. Do not invoke undocumented debug command or bypass stage dispatch.

## 3. Independent exposure marker
0x6391d89c loads ctx+0x1e00, passes to 0x638753ec; the latter writes halfword to 0x64751294. Another PIC reference 0x63874bae reads that same location. The field is a latched capture-related value, not necessarily live shutter speed or always updated. Compare after 3.2s and 4s captures in the same boot to test the S1 logarithmic encoding hypothesis and relation to C. Do not assume expected codes as prerequisites.

## 4. Next required test
S2 module gathers A/B (reference only), C, latched shutter-code, and DFENR raw byte/high nibble, using fixed addresses behind 8 code signatures totaling 294 bytes, 3 pointer checks and 2 stable snapshots. No arbitrary pointer deref or target write. Built ELF32 ARM REL; only imports probe_kernel_read and printk. Module self-rejects (-125); not resident.
Artifact work/a7m3-403/s2_se_probe/a7m3_s2_se_probe.ko, 3516 bytes, SHA256 7ab2b39c6afd9f31547b70d7aaabf3b8ba000af088533c03f2dccc23cffd6554.
Test guide: ../../../docs/A7M3_403_S2_STAR_EATER_TEST.md. (Project-relative path docs/A7M3_403_S2_STAR_EATER_TEST.md.)
Do not produce or execute any write experiment until these runtime data and capture context behavior are understood. Runtime gate is the current blocker, not lack of firmware backup. If no valid exposure marker during service mode, a new diagnostic observation design is required rather than speculative patch.

## 5. Upstream
Issue 21 still shows a contributor's reported A7R3 3.10 working proof-of-concept, last visible comments dated Dec 23, with detail/PR pending. It corroborates multi-stage candidate approach but supplies no code or address to port. No upload or external publication performed.

## Runtime checkpoint 1 (2026-12-26)
User's 4.03 camera reported `/tmp_network` tmpfs and the correct 3516-byte S2 module. Initial idle snapshot at uptime 383.901215: `MATCH A=1300 B=ffff C=1000 Tv_latched=fffe DFE_byte=00 override_hi=0; sample only, no patch`. Self-rejection Operation canceled as expected. User exited service shell and began shooting. All signatures/pointers passed on that boot. C backing field is 0x1000, DFE override high nibble is 0 (use stock selection); Tv latch 0xfffe is an initial/sentinel-like value, not measured exposure. Do not infer that C triggers at four seconds (or one second) without matched live Tv measurements. Check uptime and tmpfs file persistence after re-entry.

## Runtime checkpoint 2
Same boot retained S2 module and initial log. User reported 4 captures then snapshot Tv=0x0aaa (last exposure not independently identified). Isolated 3.2s: log 1046.426486 Tv=0x0e56; isolated 4s: log 1123.100893 Tv=0x0e00. Both A=0x1300 B=0xffff C=0x1000 DFE_byte=0x00 high nibble 0. This confirms exposure code changes by 0x56 over 1/3 EV and the threshold C backing value is above both shutter codes. Given the comparator's <= semantics, C alone is not the direct 3.2/4s transition. Other gating still possible. Proceed with isolated experimental DFENR native override, not C or A/B edits.
