# RAW spatial filtering / Star Eater

2026-12-25: Based on the locally saved Issue #21 page and prior offline research.

- Upstream discussion: https://github.com/Kevin2651486613/a7r3-ram-extension-menu/issues/21
- Contributor jimtjames reported a working RAM-only proof of concept on a US A7R III 3.10 for disabling Star Eater and colored polygon artifacts, tested against dark, flat and real star images. This is their report, not independent verification.
- The local checkout at 1709ae76035cebea768e862f8745dee37fcf5da5 did not include the implementation. Await the detailed defect-handling map and PR; don't assume its method is a zero-text patch.
- A7M3 4.04 and A7R2 4.01 both contain Stage_BFNR, LongExpDefectCorr, and Stage_DfeRawTransSnrBranch. Long-exposure defect modes and thresholds are homologous, but mode zero is not proven to disable spatial filtering. See per-model research logs.
- Keep the RAW processing work separate from 14-bit BULB. Compare uncompressed RAW mosaics at 3.2/4/30 seconds and equal-time long BULB exposures. Use same-color neighbor distribution, FFT/noise spectrum and actual stars; retain black-level and necessary calibration.
- No Star Eater switch, hot-pixel bypass, or Minimal RAW implementation has been verified locally.

## 2026-12-26 S0 update
See [4.03 static stage localization](a7m3-403/star_eater/README.md). BFNR and DFE RAW transfer branches now have confirmed string xrefs and code entries; mode 0 continues through a common correction parameter worker, so it is not proven to disable Star Eater. No new camera action or patch.

## 2026-12-26 S3 update
[S3 RAW A/B report](a7m3-403/star_eater/S3_DFENR_EXPERIMENT.md): RAM override and restoration verified, but 24 S3 RAWs retain the color-neighbor clipping fingerprint. Do not deploy this override as a Star Eater fix. S4 offline localization needed.

User decision 2026-12-26: pause S4 until upstream Issue 21 implementation is available; prioritize D0 astro display and M0 interval metering.
