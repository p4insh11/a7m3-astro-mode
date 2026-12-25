# A7M3 4.03 stock dark-frame baseline
2026-12-25, 32 user-acquired samples. Offline read-only analysis; no modification or camera connection. No ARW files, image metadata identifiers, absolute paths or individual file names are included here.

## Inventory and method

All 32 originals report ILCE-7M3 v4.03, ISO 100, compression=1 (uncompressed), Bayer 6048×4024, active 6000×4000 at offset (12,12), black-level tags 512 for all four CFA phases. Four groups of eight images: 3.2 s, 4 s, 30 s timed, and BULB 31 s (EXIF; intended 30 s but actually 31 s). The acquisition protocol requested mechanical shutter, single-frame drive, LENR off; those settings have not been independently decoded from MakerNotes. The 3.2 s and 4 s groups follow the 30 s and BULB groups in file-number order; temperature was not logged.

The TIFF raw sub-IFD contains a single little-endian strip of 16-bit stored integer codes (48,674,304 bytes). Directly read that strip and analyzed 3 non-overlapping 1024×1024 mosaic ROIs (center, upper-left, lower-right), preserving exact codes; 3,145,728 pixels per image, 25,165,824 per exposure group, separated by four Bayer phases. No raw decoder processing, debayer, scaling, or black subtraction. Pixel-level sample counts aggregate equally sized ROIs. Temporal noise is std(two-frame difference)/sqrt(2) for consecutive non-overlapping frame pairs, averaged across phases/ROIs/pairs; includes dark signal and processing effects, not a calibrated input-referred read noise.

## Results

| Group | RAW BitsPerSample tag | White level | Mod-4=0 fraction | Code gap GCD | Pair temporal noise (stored DN) | Center > max of 8 same-phase neighbors + 4 (count, ppm) |
|---|---:|---:|---:|---:|---:|---:|
| 3.2 s | 14 | 16383 | 37.23% | 1 | 1.030 | 22936, 911.39 |
| 4 s | 14 | 16383 | 35.98% | 1 | 0.987 | 57, 2.265 |
| 30 s | 14 | 16383 | 36.92% | 1 | 0.962 | 318, 12.636 |
| BULB 31 s | 12 | 16380 | 100% | 4 | 1.733 | 405, 16.093 |

Stock BULB is clearly quantized to 4-DN steps in the stored 14-bit-scale coordinate system, while ordinary capture has 1-DN steps and all mod-4 residues. This provides strong baseline evidence of 12-bit vs 14-bit effective stored precision; the underlying ADC configuration itself is still not directly measured. The pair noise ratio BULB/timed is approximately 1.80 in stored DN; the comparison is 31 vs 30 seconds and no temperature correction was performed.

At 3.2 s vs 4 s, the count of pixels more than 4 DN above their local same-phase neighbor maximum decreases ~402 times (99.75%). This occurs across all 4 CFA phases. Both groups have 14-bit tags and 1-DN code gaps, so 12-bit quantization is not the explanation. Persistent-position check: 108 pixels are above this criterion in all 8 frames of the 3.2 s group; only two positions satisfy it even once in the 4 s group (three occurrences total), and zero positions satisfy it in all 8. This is strong evidence of the long-exposure extra suppression commonly associated with Star Eater. It does not identify the exact pipeline stage or prove loss of real star signal on its own. Green-channel cross-phase neighbors and FFT analysis remain to be tested. An equal-duration A/B toggle and a real star field remain necessary for validating a proposed filter bypass.

## Next

1. Preserve these originals locally as stock controls; no upload of camera files.
2. Obtain 4.03 firmware read-only; compare target capture-mode code and full signature with 4.04 0x6391c292, not blindly applying its offsets.
3. Confirm runtime mapping, LENR fallback and RTOS synchronization before any RAM patch.
4. Capture matched 30 s vs 30 s BULB after safe candidate activation and after reboot, with unchanged settings/temp; repeat at ISO 800 and add appropriately exposed flats. Separate spatial filter experiment from bit-depth experiment.

## Reproduce (local only, macOS clang++ or equivalent C++17 compiler)

Copy the scripts to a local scratch directory; do not commit inventory.json or per-frame statistics. The source images should be grouped as 3.2s, 4s, 30s, bulb.

```sh
python3 inspect_arw.py "/path/to/a7m3 test" > inventory.json
clang++ -O3 -std=c++17 raw_pair_stats.cpp -o raw_pair_stats
python3 run_stats.py "/path/to/a7m3 test"
clang++ -O3 -std=c++17 persistent_hot.cpp -o persistent_hot
```

For the persistent comparison call the last program with width height then 8 pairs of path and strip offset for 3.2s followed by 8 pairs for 4s (from inventory.json). The program selects identical mosaic positions in three ROIs. See persistent_hot.csv and summary.json for the actual aggregate results. On non-little-endian hosts the C++ strip reader requires byte swapping.
