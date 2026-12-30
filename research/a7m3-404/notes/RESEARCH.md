# ILCE-7M3 v4.04: astrophotography firmware research
Date: 2026-12-25
Scope: static analysis, no camera connection or firmware writes.

## Acquisition checkpoint
- Source: ~/Downloads/Update_ILCE7M3V404.exe
- Size: 339275208 bytes; matches Sony official Windows 4.04 listing.
- SHA-256: 8c356688a70946a855191e99fd4d9096a5c3d4263f3f11065605eaea45639d57 (locally computed; not compared against an official digest).
- Sony Packaging Tool inverted CAB at offset 0x71a24, size 338799086. All 10244 compressed data-block checksums in CAB folder #0 verified.
- CAB member: FirmwareData_ILCE7M3V404.dat, 335395240 bytes. The local macOS bsdtar decoder errored (LZX decompression failed -25), producing an incomplete sparse DAT. Do not use this DAT: no valid DEND/CRC. Retain original EXE.
- Alternative: obtain official Mac DMG (Update_ILCE7M3V404.dmg), mount read-only, look for FirmwareData*.dat in updater application bundle. Alternatively use a known-good CAB decoder (7-Zip) on the decoded CAB. Validate DAT CRC and internal model/version before reading firmware contents.
- Existing local fwtool vendor copy contains CXD90045 decoder and usable Cryptodome dependency.
- GitHub shell network/DNS restricted: A7R3 and AlphaPrism repos not cloned.

## Target A: real 14-bit BULB
Reference repositories:
- https://github.com/Kevin2651486613/a7r3-ram-extension-menu (src/modules/a7r3_bulb14.c; src/kmod/a7r3_bulb14.c; src/kmod/a7r3_fl4.c; src/kmod/a7r3_fl4_abi.h)
- https://github.com/AlphaPrism-dev/prism-research (A7M3 4.04 RAM loader documented and tested for other mods).
No A7M3 patch address verified yet. Compare capture mode and ADC/readout selection plus RAW pipeline metadata with ordinary 14-bit single capture; reject 12-bit data padded into a 14-bit container.

## Target B: RAW spatial filtering
Reference: https://www.markshelley.co.uk/Astronomy/raw_data_filtering.html
Reference: https://blog.kasson.com/a7iii/a7iii-long-exposure-spatial-filtering/
Prior work reports additional spatial filtering at ~4 s on A7 III. This is not proof of the exact threshold on current FW4.04; measure it. Distinguish dynamic neighboring-pixel suppression from permanent defect correction, long-exposure dark subtraction and JPEG/video NR. Target only long-exposure RAW spatial suppression; preserve sensor calibration, black levels, PDAF correction, fixed-defect correction unless explicitly investigated separately.

## Candidate file inventory (not yet extracted)
av-cam.bin, im.elf, libObj.so, libmpr.so, /usr/sabin, imaging-related kernel modules.
Search anchors (hypotheses, not verified symbols): Bulb, bitDepth, ADC, RAW, ImagerCtrl, Still, Shutter, DPC, defect, hotpixel, median, spatial, noise, long exposure.
Verify ELF class/machine/hash and RTOS provenance for both bodies. Derive addresses only from per-build binaries, never transplant A7R3 offsets.

## Test matrix
Singleton captures, uncompressed ARW, LENR off, fixed shutter mode/ISO/temperature; baseline at 1, 3.2, 4, 5, 30 s and BULB 30/120/300 s. Take 10+ repeated dark frames and suitable flats per group.
For 14-bit: compare raw native integer residue distributions, histogram occupancy, saturation, read noise to ordinary 14-bit and stock BULB.
For filter: analyze same-colour CFA center value vs max of neighbors (8 R/B and test both 8/12 G), residual distribution and noise spectrum; test 3.2 vs 4 s and equal-time mod on/off. Confirm small-star photometry and color on tracked sky fields. Baseline, A only, B only, A+B. No camera modifications until firmware identity and candidate behavior verified.

## 2026-12-25 DMG follow-up: extraction and static evidence
- Official-sized Mac DMG 336144990 bytes. Local SHA-256 7a45ce2ae08fb6b0d900541029e138651cbe13b1c2a9c27c802d2aa4310f43cd.
- hdiutil failed with device not configured; instead read raw UDIF data, identified contiguous UFU magic at 0x67000 and copied the five bounded chunks through DEND. Valid CRC ef01a1da; DAT SHA256 7f5c9597ee8ceb5a80255976a6e8cd8035639b4362dd7bd328ca2f6401846bda. This supersedes failed CAB extraction.
- FDAT decoded by existing fwtool CXD90045; verified internal header CRC, model 0x71030014, region 0x0, version 4.04. firmware.bin is a TAR of 333936128 bytes. All four extracted partition images match their internal CRC32 and size in 0701_part_image_sum/part_image.sum. See partition_integrity.json.
- nflasha3 FAT12: av-cam.bin 18449784 bytes, ORIL v4; SHA256 e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7.
- nflasha15 ext2: 427 regular files exported into extracted/usr_verified (bin/lib/kmod/sabin/scenario); initial debugfs rdump generated incomplete/permission-warning output in extracted/nflasha15, DO NOT USE.
- libObj.so ELF32 ARM SHA256 1117453a969c9dedeb9bf6b006514fd9c2644a79085590a797189df109d64d23. im.elf ELF32 ARM SHA256 de26c4b208d9d4524a0d0e76474b626ddd5902a868c2b271d19ec1c7caffdbe5.
- No stock file changed, no hardware connected, no runtime modification.

### Local A7M3 RTOS evidence
Base 0x635c6000 inferred from image header (first branch plus ORIL v4, linked header addresses), confirmed by exact string pointers and reconstructed PIC references. On CPU Thumb function pointers have bit 0 set; addresses below are instruction VAs, not file offsets. Use address minus 0x635c6000 for file offset. Never treat these static VAs alone as writable physical addresses.
- IMX410 RTTI name at VA 0x63f02ca4; typeinfo candidate 0x646f02b0; vtable candidate 0x646bb138 (first function pointer 0x637b2341).
- IMX410 driver-param typeinfo 0x646f1df4; vtable candidate 0x646bb248.
- ExpRead log anchors: SplitExpRead at xref 0x63908c8c; ReadExecute at 0x63908e08. These reference bulbFrameCount and snr_expread_count. Not yet bit depth patch.
- LongExpDefectCorr Mode Error is called at 0x63907fa2. The preceding code reads capture-context [r4+0x814] at 0x63907f6c. Values 0/1/2 branch differently: 0 calls 0x63dc6cf2, 1 calls 0x63dc6c54, 2 conditionally calls that same helper or skips it. Both helper paths can dispatch 0x63bee890. They may implement distinct static/dynamic correction paths; mode 0 not proven disable.
- Mode stores located at 0x63909576, 0x63909590, 0x6390959a, 0x639095a2. Source checks sensor/correction parameters including a 16-bit value from 0x637b56f8 and comparison against capture-context +0x1e00; meaning and units unknown, do NOT assume shutter-time threshold yet.
- 0x63902d24 function checks context +0x814 == 1, merges defect data via 0x63cee642 and invokes 0x63cee646 (tail-call to 0x637b97cc); latter is linked to CorrectLongExpDefect_SA error log at 0x63902e5c. This is concrete long-exposure defect-correction candidate, but no proof that its action is Star Eater filtering.
- 0x6390a2b0 references Stage_Branch_LoadLongExpDefCorData.
- 0x637bc028 (and others within same routine) references buildLongExpCapData_DDC.
- 0x6378c14c references rcraw_spatial_equal; could be unrelated calibration. Do not assume this literal implies Star Eater.
- sa_defect.bin header SADEFECT0x01; sa_dfdet.bin ZITTOOLS0x03. sa_star.bin is named STAR and RTOS exposes job_YC_SetCapStar; do not equate it to astrophotography's Star Eater.
- 0x63bed9c6 references 'bulb Table'; context appears calibration-related based on neighboring table paths, do not interpret as ADC bit-depth selection.
- Static PIC xrefs and disassembly saved in pic_xrefs.txt and disasm_candidates.txt (programmatic Capstone disassembly; Ghidra not yet connected).
- Next: obtain A7R3 public repo ZIP to identify the underlying patch site / original instruction signature, then match semantically to A7M3; independent RAW filter research continues by differentiating long-exposure defect correction from actual image-domain clipping using baseline ARW tests.

## A7R2 4.01 cross-model follow-up
See ../../a7r2-401/notes/RESEARCH.md for verified extraction and homologous code pairs. Both cameras share the three-mode LongExpDefectCorr path and threshold comparison structure. Direct parameter-producing calls at 0x6390955a -> 0x63ceca0a and R2 0x43882eac -> 0x43b8b278 precede sentinel check; prior hypothesized parameter attribution remains unverified. SetRawBitNum maps enum 0/1/2 to 4/8/16 in both models; not evidence of 14-bit ADC control.
