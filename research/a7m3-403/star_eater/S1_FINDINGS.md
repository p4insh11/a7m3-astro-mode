# S1 — RAW clipping fingerprint and threshold separation (2026-12-26)
All work offline. No camera connected, no new patch, no flash write. Prior R4 14bit BULB remains separate.

## 1. 50-frame mosaic reanalysis: color topology
Reused the inventory of 32 stock + 18 R4 dark frames, exactly the same three 1024x1024 ROIs per image and direct uncompressed 16-bit storage codes, CFA RGGB, ISO100, black=512. All 50 processed successfully. No filenames or images in results.

Tested same-phase cardinal 4 neighbors (distance 2); same-phase 8 (add diagonals distance 2); for green, cross-green 8 (same-phase cardinal 4 + opposite-green phase diagonals distance 1), and cross-green 12 (same-phase 8 + opposite-green diagonals distance 1).

For bright centers at least 8 DN above black, compare center against neighborhood maximum. Counts are observations, not independent stars or pixel coordinates. Full results in neighbor_topology.json.

| Group | R/B bright centers | R/B equal to same-phase 8 max | Green bright centers | Green equal to cross-green 8 max | Green above cross-green 8 max |
|---|---:|---:|---:|---:|---:|
| 3.2s stock | 5756 | 28 | 6165 | 20 | 6139 |
| 4s stock | 36 | 36 | 23 | 23 | 0 |
| 30s stock | 326 | 325 | 255 | 255 | 0 |
| BULB stock | 993 | 966 | 888 | 883 | 4 |
| R4 30s | 2326 | 2241 | 2274 | 2257 | 14 |
| R4 BULB 30/31s | 2578 | 2485 | 2459 | 2433 | 13 |

Key finding: long-exposure groups show a distinctive cap at the same-color neighbor maximum. With R4 BULB, 98.94% of bright green centers equal the cross-green max vs 0.32% for the stock 3.2s group. Only 13/2459 are above it vs 6139/6165 at 3.2s. R/B also have 96.39% equality at same-phase 8 in R4 BULB. R4 did not eliminate this signature: the change to 14-bit storage precision and spatial clipping are distinct.

**Important methodological correction**: in the prior same-phase-only comparison, green pixels that exceed the same-phase max may still be clipped to the other green phase. Here, stock 30s green gt4 count falls from 313 (same phase 8) to 0 (cross-green 8); R4 BULB from 1915 to 15. This avoids falsely interpreting green cross-phase intensity as unfiltered signal. Cross-green 8 and 12 produce identical bright8 equality/counts in these data; these dark data cannot determine the exact kernel geometry. Quantization in stock 12bit BULB inflates equality; favor 14bit-vs-14bit comparisons. Temperature and actual stars remain unverified.

## 2. Three distinct threshold-backed paths (not three confirmed filters)
All compare the same candidate exposure code at ctx+0x1e00 with independent global fields. Both A and B reference one parameter block, C another; addresses are static linked VAs. All three on-disk values zero (not live values).

| Label | Getter | Backing field | Comparator | Result |
|---|---|---|---|---|
| A | 0x637b5208 via 0x63cec9fe | 0x6404d49a (block +0x3a) | 0x63906ba4 | ctx+0x6740, extra capture mode checks; getter can return sentinel 0xffff based on object+0x274 |
| B | 0x637b522c via 0x63ceca04 | 0x6404d4fe (block +0x9e) | 0x639099c2 | ctx+0x6745, gated by ctx+0x770 and ctx+0x774 |
| C | 0x637b56f8 via 0x63ceca0a | 0x6404d56e (block +0xe) | 0x63909584 | LongExpDefectCorr mode at ctx+0x814 |

Reproducible literal/PC reconstruction: A/B pointer slot 0x6475957c -> 0x6404d460, C pointer slot 0x64758228 -> 0x6404d560. The three fields are zero in the linked image. The contiguous pointer table 0x646f1e70 contains both blocks, suggesting runtime initialization from an imager config structure; initialization path remains unproven. A's backing value is not necessarily its effective threshold.

Exposure code hypothesis: 0x63d3d5d0 reads the same ctx+0x1e00; for >0x1000, code computes 1000 >> ((code-0x1000)>>8). This strongly suggests a shutter-related logarithmic code with an increment of 0x100 per doubling of speed (not milliseconds). If 0x1000 is 1 second and this encoding extends to lower values, a 4s threshold would be approximately 0x0e00; 3.2s about 0x0e53, but neither absolute anchor nor actual runtime threshold is verified. Do not change a threshold based on this extrapolation.

A7R2 4.01 homolog C getter 0x437186d0 has identical instruction shape (global +0xe), comparator 0x43882ec8 uses ctx+0x1414 and writes ctx+0x7b8. Thus C-mode path is conserved across two different sensors, not a demonstrated common filter implementation.

## 3. S1 read-only threshold snapshot
Built offline: work/a7m3-403/s1_threshold_probe/a7m3_s1_probe.ko (3028 bytes; SHA256 9d0d4cff0f0859dee64cd06ba0d6d96b111197832d7d55d030fdfbf8f7fa255f).
Source tools/s1_threshold_probe. Gate: exact image digest at build, four live code signatures (total 156 bytes), both expected pointer slots, two identical snapshots. No arbitrary pointer chase, no writes to RTOS, no patch, deliberate -125 self-rejection as in R1. ELF32 ARM REL, relocation types ARM_ABS32/ARM_CALL, sole undefined symbols printk and probe_kernel_read. Not yet run on camera; this may return zero/uninitialized values in service mode and cannot establish capture-time mode selection. The module is NOT a filter bypass.

Deferred runtime test: use same 4.03 service environment already verified for R1; transfer only to /tmp_network tmpfs. Do not run until camera is available and cold-boot stock is confirmed. Expected kernel log MATCH threshold_A=... etc. Collect values; no new test is required now. If all are zero/ffff or mismatch, stop; then focus on initialization producer rather than guessing. No persistence or Flash writes.

## 4. Work remaining
- Map SA/DFE implementation and separate permanent defect correction from neighbor-max clipping. Narrow active capture conditions for A/B/C using static caller paths.
- Reproduce the actual filter signature in controlled equal-duration A/B with R4 state fixed. Require matched flats and stars as well as darks.
- Only generate a filter patch once a causally supported gate and buffer/RTOS safety are established. The existing S1 snapshot is intentionally read-only.

## Reproduction
```sh
python3 trace_thresholds.py /local/A7M3/av-cam.bin /local/A7R2/av-cam.bin > threshold_trace.txt
clang++ -O3 -std=c++17 neighbor_topology.cpp -o /tmp/a7m3_neighbor_topology
python3 neighbor_topology.py "/local/a7m3 test" /local/inventory.json /tmp/a7m3_neighbor_topology neighbor_topology.json
```
Use the existing private 50-frame inventory with paths held locally. No user identifiers are in this report.
