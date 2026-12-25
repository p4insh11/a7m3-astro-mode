# A7R2 4.01 / A7M3 4.04 cross-model imaging research
2026-12-25. Static analysis only; no device connected, no firmware or camera writes.

## A7R2 acquisition and validation
Source ~/Downloads/Update_ILCE7RM2V401.dmg (267199906 bytes), SHA256 a72f8e3ad329ac8fdb916e9db1a82b02f6d0c9a698c130658d6ab7a7a5a5a1ed (local digest only, not compared with published hash).
UFU at DMG offset 0x6d600. DAT length 265366704; DEND CRC f71736c0 verified. FDAT decoded with CXD90014; internal header CRC passed; model 0x51030034, region 0, version 4.01.
All 5 partition image CRC32 and lengths match the internal checksum manifest (partition_integrity.json).
nflasha3 TPZL decompressed to FAT12 image 27394048 bytes; extracted av-cam.bin 13386980 bytes; SHA256 a7ba80fca928a77c47d6b99c8f64660992d9f59f4a0852ead1d715aaa1e8b417. ORIL v4, linked base candidate 0x43541000 supported by header addresses and PIC cross-references. IMX251 RTTI present. A7M3 has IMX410 RTTI, ORIL v4 and linked base 0x635c6000.
Other four partitions verified but not unpacked beyond image extraction.

## Cross-model matches (static VAs, not patch addresses)
| Semantic anchor | A7R2 | A7M3 |
|---|---|---|
| SplitExpRead PIC string load | 0x4388249c | 0x63908c8c |
| ReadExecute PIC string load | 0x4388264c | 0x63908e08 |
| LongExpDefectCorr mode read | 0x43881bce [r4+0x7b8] | 0x63907f6c [r4+0x814] |
| Mode 1/2 helper entry | 0x43ba6a24 | 0x63dc6c54 |
| Mode 0 helper entry | 0x43ba6a74 | 0x63dc6cf2 |
| Shared correction-data helper entry | 0x43ba68d2 | 0x63bee890 |
| Corrections mode assignment stores | 0x43882ed4, 0x43882ede, 0x43882ee6 | 0x63909576, 0x63909590, 0x6390959a, 0x639095a2 |
| CorrectLongExpDefect_SA error PIC string load | 0x4394cdfa | 0x63902e5c |
| buildLongExpCapData_DDC PIC string load | 0x43721ebc | 0x637bc028 |
| SetRawBitNum PIC string load | 0x436673a8 | 0x636de77c |

The mode selector matches structurally: compare returned parameter against 0xffff, check [r8+0x6e], conditionally compare a 16-bit threshold (R2 context+0x1414, M3 context+0x1e00), then choose modes 0/1/2. A7M3 adds [r4+0x825] test. The direct threshold-helper calls preceding sentinel comparison are 0x43b8b278 and 0x63ceca0a respectively. The meaning/units of those fields remain unknown. Both dispatch branches call a shared correction-data helper (with arguments 1 or 1/2); not evidence for a simple off switch. The mode pathway is confirmed homologous across both generations; relationship to actual spatial filtering of star pixels remains unverified. The DDC logs and tables could concern fixed/long-exposure defect maps, rather than neighbor suppression. Do not disable static correction indiscriminately.
SetRawBitNum functions also structurally identical: enum 0/1/2 -> 4/8/16, not 12/14. Likely storage/processing width; NOT a proven ADC bit-depth selector. Check sensor-specific readout mode tables and acquisition commands instead. A7R2 has HAPI_SmoothBulb_SplitExposureSetting and Stage_BULB_SplitReadExecute xrefs; may help trace older capture pipeline. No 14-bit BULB patch yet for either model. A7R3 reference source still unavailable via shell GitHub DNS.
Evidence: pic_xrefs.txt, cross_model_disasm.txt, ddc_dispatch.txt, readout_xrefs.txt, raw_bitnum_disasm.txt.
Next: derive function semantics from imager driver tables, partition 15/16 application layer correlation, and controlled uncompressed RAW baseline tests distinguishing image-domain filtering from defect-map correction. Never transfer virtual addresses between bodies or assume runtime mapping.
