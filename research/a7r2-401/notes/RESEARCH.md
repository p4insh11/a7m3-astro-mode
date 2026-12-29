# A7R2 4.01 stock firmware reference
2026-12-25. Static analysis only; no device connected, no firmware or camera writes.

## A7R2 acquisition and validation
Source ~/Downloads/Update_ILCE7RM2V401.dmg (267199906 bytes), SHA256 a72f8e3ad329ac8fdb916e9db1a82b02f6d0c9a698c130658d6ab7a7a5a5a1ed (local digest only, not compared with published hash).
UFU at DMG offset 0x6d600. DAT length 265366704; DEND CRC f71736c0 verified. FDAT decoded with CXD90014; internal header CRC passed; model 0x51030034, region 0, version 4.01.
All 5 partition image CRC32 and lengths match the internal checksum manifest (partition_integrity.json).
nflasha3 TPZL decompressed to FAT12 image 27394048 bytes; extracted av-cam.bin 13386980 bytes; SHA256 a7ba80fca928a77c47d6b99c8f64660992d9f59f4a0852ead1d715aaa1e8b417. ORIL v4, linked base candidate 0x43541000 supported by header addresses and PIC cross-references. IMX251 RTTI present. A7M3 has IMX410 RTTI, ORIL v4 and linked base 0x635c6000.
Other four partitions verified but not unpacked beyond image extraction.
