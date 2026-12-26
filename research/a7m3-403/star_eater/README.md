# A7M3 4.03 Star Eater S0: static stage localization
2026-12-26. Offline analysis only; no camera changes and no patch produced.

**Latest: [S3 experimental DFENR verification — runtime PASS, RAW clipping remains](S3_DFENR_EXPERIMENT.md)**; [S2 findings](S2_FINDINGS.md) — power-save paths ruled out, native DFENR override identified, read-only runtime gate prepared. Previous: [S1 findings](S1_FINDINGS.md).

## Evidence / scope
- Input: user-dumped 4.03 av-cam.bin (18,449,784 bytes), SHA256 e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7, identical to the extracted 4.04 component. Linked image base 0x635c6000. Addresses here describe this image; do not treat them as physical write addresses.
- Stock baseline: 8 dark frames per group, 3.2s and 4s both uncompressed 14-bit and 1-DN steps. 25,165,824 ROI samples per group, > local 8 same-phase neighbors maximum + 4 DN: 22,936 vs 57 (~402x, 99.75% reduction). See ../baseline/README.md for methodology and temperature/MakerNotes caveats. Strong evidence for exposure-dependent suppression, not a causal identification of the code stage.
- R4 BULB14 remains independent. Do not combine changing bit depth with the filtering experiment.
- Upstream issue 21 reports a reversible proof of concept for A7R3 3.10; no released implementation identified in the issue/local reference checkout as of this review. No offsets transplanted.

## New concrete findings
Heuristic Thumb PIC string cross-references were rescanned and relevant instruction sequences inspected. The Stage_* names are identified via their log messages, not recovered function symbols.

| Candidate | Function entry or local sequence | Evidence | Interpretation / limitation |
|---|---|---|---|
| Exposure defect mode | 0x63909556–0x639095a8 | Calls threshold getter via 0x63ceca0a -> 0x637b56f8; sentinel 0xffff; compares a halfword at ctx+0x1e00, writes mode ctx+0x814 | Exposure-related candidate; actual units and value not proven |
| Defect parameter dispatch | 0x63907f60–0x63907fb8 | Tests mode 0/1/2 and calls separate helpers | Not a single no-op switch |
| Defect merge / SA correction | 0x63902d24 | Mode == 1 gate; logs LongExpDefectPixMerge ERROR / CorrectLongExpDefect_SA ERROR | Plausibly important for long-exposure defect correction; not established as image-domain neighbor clipping |
| BFNR | 0x639000d0 | Acquires SA function (0x639000e6), allocates output via 0x638ece88, configures job via 0x6390017c -> 0x6397599c, starts via 0x6390019c -> 0x63b0fe10, releases via 0x63900202 -> 0x63b0fd28 | Separate processing stage with output buffer bookkeeping. Never return success early or bypass whole stage without proving buffer ownership |
| DFE RAW transport | log xref 0x6390898a | Raw transport stage log; downstream buffer/state checks | No confirmed filter gate |
| DFE RAW transfer SNR branch | 0x6390a0a0 | ctx+0x774 == 2 gate; log xref 0x6390a0e8; creates subsidiary context and transfers buffer handles | Branch orchestration, not proven filtering algorithm |
| Load long exposure defect correction data | 0x6390a240 | log xref 0x6390a2b6; subsidiary context construction and result handling | Likely data loading / dispatch; don't remove whole stage |

### Mode 0 is not a blanket defect correction disable
The branch at 0x63907fb4 dispatches to 0x63dc6cf2 for mode 0. That helper always passes r1=1 to common worker 0x63bee890. The alternate helper at 0x63dc6c54 sets r1 to 1 or 2 based on 0x637bc5f0, and also invokes 0x63bee890. Both prepare associated geometry/configuration and call the common worker; the latter continues into 0x63dc6bbc and parameter-processing helpers. A change to mode 0 could affect multiple defect-table pathways, and is not evidence of disabling Star Eater. Likewise mode 1/2 selection uses the predicate at 0x63cee64a, which compares a nested parameter to 5, not an independent shutter time comparison. The 16-bit threshold getter reads a global-pointer-backed field at +0xe, not an immediate literal for 4 seconds. Static PIC reconstruction yields base 0x647538b4 + 0x4974 -> pointer slot 0x64758228 -> 0x6404d560; getter reads halfword 0x6404d56e. The initial on-disk block is zero-filled (96 bytes inspected), so the threshold needs a runtime/configuration producer; the static zero must not be interpreted as the exposure threshold. These addresses reflect the linked image, not a live read.

### BFNR is distinct from the long-exposure selector
Confirmed independent stage lifecycle: acquire -> output allocation -> job parameter setup -> start -> release -> downstream bookkeeping. Associated log anchors include job_YC_Set_param_bfnr and mailbox values. This shows BFNR is not just a boolean option and skipping the stage risks invalid output. Its applicability to ordinary single-shot RAW or the 3.2/4s transition remains unknown.

## S1 next steps / acceptance gate
1. Trace the producers of ctx+0x1e00 and the threshold getter's backing data and derive actual exposure units, including shutter type and sensor mode. Establish which mode is selected at 3.2/4/30s/BULB. A log string is not proof of behavior.
2. Follow caller paths for long-exposure defect merge and the BFNR job configuration, determine separate permanent-defect and exposure-dependent paths. Check whether the actual clipping operation is in SA/DFE rather than ARM orchestration. Local dump also contains dfe_app.bin / dfe_dat.bin / sabin data; those are prospective offline inputs, not verified filter implementation.
3. Compare with A7R2 homologous paths and upstream details as available. Do not infer portability solely from sensor family or stage names.
4. Only after a narrow, causally supported candidate exists, design read-only runtime observation; no RTOS text write, Flash write, or persistent config change at S0. Live instrumentation must respect RTOS synchronization (Linux stop_machine alone was not proved sufficient).
5. Equal-exposure A/B later: uncompressed RAW, fixed ISO/shutter/LENR/temperature, ≥8 dark frames at 4s and 30s, genuine tracked star field with repeated exposures, matched flats. Evaluate same-phase and cross-green neighbor maxima, noise spectrum and star photometry versus stock. Require unchanged code precision, dimensions, black levels and calibration; compare filter OFF vs ON with R4 state fixed. More hot pixels alone is not proof that star signal is recovered.

## Reproduction
With a local copy of the exact SHA-gated av-cam.bin, Python 3 and Capstone 5.x:
```sh
python3 trace_anchors.py /path/to/av-cam.bin > anchors.txt
python3 disassemble_stages.py /path/to/av-cam.bin > stages_disasm.txt
```
The scanner uses a heuristic LDR-literal + ADD-PC pattern (possible false positives). Disassembly is raw Thumb, including occasional data bytes. Cross-references were checked against nearby instructions. No firmware/dump files uploaded or packaged.
