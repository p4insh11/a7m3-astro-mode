# S3 / DFENR experimental A/B (4.03 only)
Data-only override of one byte: 0x64340d14: 00 -> 10 (high nibble 1 means IsDfeNrDisabled returns 1 at 0x639a2f66); off restores 10 -> 00. Do not equate this with proven Star Eater removal. Exact byte confirmed by S2 multiple captures. The DFE predicate only chooses alternate parameter path, and may have effects beyond spatial filtering. No code, Flash, permanent calibration or backup setting writes.

Build uses 8 exact code signatures (294 bytes) from S2, fixed pointer check 0x6475a59c -> 0x6433f8e0, two equal initial reads, expected byte transition, one fault-guarded STRB and DSB/data-cache clean, readback after write. Linux stop_machine does not pause independent RTOS; camera must be idle; data cache visibility to RTOS not independently confirmed by Linux readback. On unexpected readback/fault refuse further writes, normal shutdown when idle. No forced loading. Both modules self-reject (-125). R4 remains OFF during S3.

Artifacts (relative to Codex workspace, local only):
- work/a7m3-403/s3_dfenr/a7m3_s3_df_on.ko 4052 bytes SHA256 63bda68ac48883193f774369449c3026672d4fcd99cb83e714065b4ddfc0a043
- work/a7m3-403/s3_dfenr/a7m3_s3_df_off.ko 4036 bytes SHA256 68c4ee195e0fae8d87b5462f3857d2c2128813ffd7e12e8238af282249682b84

Test: before enabling check no camera operation, stock cold boot, S2 DFE_byte=00, both modules staged in tmpfs and verified by pull+SHA256. First run ON and S2 readback; expect OVERRIDE_OK and DFE_byte=10. Shoot one 4s RAW; after writing verify S2 still 10; if valid, collect ≥8 frames 4s and ≥8 frames 30s, same ISO100, uncompressed RAW, LENR off, lens capped. Keep test folders separate from stock/R4. Afterwards restore and verify DFE_byte=00; take matched OFF 4s and 30s if practical. If on-state is lost during capture, do not assume the output is affected; record logs. If unexpected byte or capture abnormal, stop normally; avoid reset during writes. Evaluate RAW direct integer strip, dimensions, black levels, mod4, neighbor-max exact equality and cross-green topology, and later matched flats/stars. Nonzero hot-pixel count alone is insufficient. No GitHub upload or hardware execution during offline build.

## Runtime checkpoint (2026-12-26)
- 112.583088: OVERRIDE_OK changed byte=10.
- 128.226722: S2 Tv=fffe DFE=10 hi=1.
- 350.497002: after 4s capture, S2 Tv=0e00 DFE=10 hi=1.
- 1102.778361: after all requested captures, S2 Tv=0aaa DFE=10 hi=1. User reported all captures finished. The override persisted throughout the observed endpoints; this is not proof the RTOS consumed it or that RAW clipping changed. Await restoration log and new ARW files.
- 1149.399332: RESTORE_OK changed byte=00.
- 1163.302925: independent S2 MATCH A=1300 B=ffff C=1000 Tv=0aaa DFE=00 hi=0. Runtime readback confirms the intended override byte was restored. ON/OFF lifecycle PASS; imaging efficacy pending ARW analysis.

## Imaging result: negative (2026-12-26)
User provided 24 uncompressed RAWs, 8 per DFENR-disabled group. All ISO100, RGGB, 6048×4024, black 512. 4s and 30s have 14-bit tags and white 16383; BULB (7×30s, 1×31s) retains 12-bit tags and white 16380, unlike R4. Stock BULB is 8×31s; exposure matching is approximate for BULB only. No R4 active in S3. Excluded the separate cx folder from analysis because its session label is not established.

Full-interior mosaic (128-pixel margin each side, 5792×3768) reprocessed for 56 frames (32 stock, 24 S3); each group has 174,594,048 mosaic observations. Three fixed ROI results are also retained separately. For green centers >=520 DN, count equality and strict exceedance of cross-green 8 neighbor max.

| Group | Bright green observations | Equal max | Above max | Equal percent |
|---|---:|---:|---:|---:|
| Stock 3.2s | 42381 | 144 | 42198 | 0.340% |
| Stock 4s | 206 | 206 | 0 | 100.000% |
| S3 4s | 186 | 184 | 1 | 98.925% |
| Stock 30s | 1652 | 1645 | 0 | 99.576% |
| S3 30s | 11495 | 11354 | 50 | 98.773% |
| Stock BULB | 6000 | 5967 | 12 | 99.450% |
| S3 BULB | 12645 | 12530 | 50 | 99.091% |

Full-interior R/B same-phase 8 equality of bright centers: stock 3.2s 0.240%; stock/S3 4s 99.471/99.625%, 30s 98.948/95.018%, BULB 96.385/95.483%. The S3 30s and BULB groups have more detected bright observations; different temperature, exposure and other session differences prevent interpreting those counts as recovery of original hot pixels. The spatial clipping signature overwhelmingly persists in both CFA channels. The full-interior and original ROI analyses agree. No genuine star/flat test or same-temperature post-restore control has been performed, so do not claim S3 has no effect on ANY image property. Specifically, the tested RAM override did not remove the observed Star Eater fingerprint; whether capture consumes this override remains uncertain.

Outputs: S3_FULL_TOPOLOGY.json, S3_ROI_TOPOLOGY.json, S3_CODE_COUNTS.json. All are aggregate counts without filenames, RAWs or identifiers. The optional --full mode in neighbor_topology.py and .cpp reproduces the full-interior analysis; default ROI behavior remains unchanged.

Next: S4 offline trace of SA defect/DFE RAW parameter path and candidate per-capture gates, rather than additional shots or blindly bypassing BFNR. dfe_app.bin and dfe_dat.bin contain ARM-like executable headers; sabin/sa_dfdet.bin contains ZITTOOLS0x03 / ZIT__DET / ZIT_THIN / ZIT_MERG identifiers; these imply candidate processing components, not proof of their actual operation. The raw DFE override is not an accepted fix or persistence target.

Full storage code count (all 194,697,216 words per 8-frame group): non-multiples of four = 63.8438% (4s), 66.3640% (30s), 0% (BULB). This independently supports unchanged stored-code precision vs earlier stock capture types. It is not a direct measurement of ADC precision.
