# A7R II (ILCE-7RM2) RAW processing history — external evidence
2026-12-25. This is a literature record; not a reproduction of the tests, nor proof of any specific firmware patch. Local firmware disassembly currently covers 4.01 only.

## Versions and observed behavior
- 1.00: only Sony lossy compressed ARW available; ordinary timed 6 s ISO 6400 single shot had no detected low-pass spatial filtering in Kasson's early 2015 experiment; 13 bits present in that compressed histogram, BULB same 6 s was 12 bits and exhibited spatial filtering. High ISO (>=32000) independent spatial processing also reported in early tests. Do not equate no long-exposure filtering with totally unprocessed data.
  https://blog.kasson.com/the-last-word/sony-a7rii-bulb-spatial-filtering/
  https://blog.kasson.com/the-last-word/a7rii-read-noise-spectra-at-high-iso-settings/
- 1.10: Shelley identifies this update as extending Star Eater to exposures >=4 s; Sony release note mentions reduced chroma noise when LENR off. No uncompressed option yet. 
  https://www.markshelley.co.uk/Astronomy/SonyA7S/sonystareater.html
  https://www.sony.com/electronics/support/e-mount-body-ilce-7-series/ilce-7rm2/articles/S1F1660
- 2.00: official addition of selectable uncompressed 14-bit RAW (normal shooting). Kasson measured 14-bit histogram occupancy in appropriate uncompressed single shots and 13 bits in a compressed sample; observed digital scaling at higher ISO. BULB still limited; ordinary long exposure filter persists per Shelley's historical summary. 
  https://www.sony.com.hk/notice/20151019_e.pdf
  https://blog.kasson.com/the-last-word/sony-a7rii-fw-2-0-raw-dark-field-histograms-iso-100-1600/
  https://blog.kasson.com/the-last-word/sony-a7rii-fw-2-0-raw-dark-field-histograms-iso-1600-and-up/
- 3.00 / 3.10 / 3.20 / 3.30: Shelley groups 1.10–3.30 as long exposure filtering era. Individual intermediate versions not independently measured here. 3.30 separately measured by Kasson on uncompressed RAW at 3.2 and 4 seconds. 
  https://blog.kasson.com/the-last-word/sony-a7rii-long-exposure-spatial-filtering-with-fw-3-30/
  https://blog.kasson.com/the-last-word/reverse-engineering-the-sony-a7rii-long-exposure-spatial-filtering/
- 4.00: measured changed spatial filter; green channel less affected, red/blue still affected. Not eliminated. 
  https://blog.kasson.com/the-last-word/sony-a7rii-fw-4-0-star-eating/
  https://www.markshelley.co.uk/Astronomy/SonyA7S/sonystareater_v2.html
- 4.01: official change log overall stability only; no independent verification of identical RAW behavior in this study. Treat 4.00 behavior as hypothesis to measure rather than confirmed.
  https://www.sony.com/electronics/support/e-mount-body-ilce-7-series/ilce-7rm2/downloads/00016071

## Important cross-cutting evidence
- Kasson's 2017 R2 test at ISO 640, EFCS/uncompressed 4 s, shows spatial filtering absent in continuous Lo/Hi in that test, but ADC precision drops to 12 bits with increased read noise; R3 continuous mode does not bypass filtering. This is a differential experiment, not a verified 4.01 or BULB workaround.
  https://blog.kasson.com/the-last-word/sony-a7rii-star-eater-workaround/
- R2 FW2.00 dark-field averages near nominal black level 512 for tested cases, compressed slightly offset; does not demonstrate unmodified dark current or no clipping at all conditions. Validate distribution around bias, dark signal vs time/temp, no raw-decoder automatic subtraction.
  https://blog.kasson.com/the-last-word/sony-a7rii-fw-2-0-raw-dark-field-mean-values-vs-iso/
- R2 channel scaling and CPU lens correction artifacts reported (not characterized for every firmware release); color rings/polygons, split-sensor horizontal artifacts, and PDAF interpolation are distinct from Star Eater. The internal IR LED in some full spectrum modifications is a hardware contamination issue, not a RAW filter.
  https://www.markshelley.co.uk/Astronomy/camera_summary.html
- No verified D5100-like True Dark Current or full raw ADC bypass demonstrated by any stock R2 firmware here. No numeric 'percentage of raw' can be supported.

## Next
1. Obtain 1.00 via volunteer read-only dump, 1.10 or 3.30 and 4.00 updater images, compare av-cam and imager/SA/DCC data; 2.00 for uncompressed transition.
2. Verify 4.01 baseline: fixed ISO 640/800 and 100, EFCS and ordinary single shot/continuous low; LENR off; uncompressed; 3.2/4/30 s + equal duration 30 s timed vs BULB, 120 s BULB; multiple repeated dark frames. For 1.00, compressed only; raw-domain analysis must account for compression differences.
3. Inspect channel histograms, neighbor clipping signatures, dark-field noise spectra and optical-black availability; separate true dark-current retention from black-level offset, channel scaling and fixed-defect corrections. Don't use 4.01 compression-off as evidence of defeating processing.
