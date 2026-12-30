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

## 2026-12-30 S4 update: upstream RAW bypass available; A7M3 4.03 offline comparison
Detailed report: [S4 upstream adapt / M3 4.03 offline comparison](a7m3-403/star_eater/S4_UPSTREAM_ADAPT.md). Offline static analysis only; no camera, no device ELF, no Flash write.

### Upstream state (verified locally 2026-12-30)
- `Kevin2651486613/a7r3-ram-extension-menu`: `origin/main` is `93e65c89f48c179dfb88d84834ddd316a4c7d3d0` (v3.6.0); **PR #37 is Open** (`pr37` ref `53dcd7bdd912088a2ee549ed02169f4854ca5737`). PR adds the "RAW correction bypass" page-4 row, five single switches and "Bypass all RAW (astro)" for A7R III 3.10.
- Reference PoC: `https://github.com/jimtjames/star-divine` (`main` `dbc827371033112a33a50bb080bf726ab0769f7b5e02058bc840b77e58ccfe5c`, 2026-12-29; local copy `/Users/penn/Documents/Codex/2026-12-25/new-chat/star-divine-ref`). It turns off the same five corrections over USB/service mode in A7R III 3.10 only.
- Principle (PR #37): each correction is skipped by overwriting one data byte in Liro RTOS `av-cam.bin` (base `0x635c6000`, physical = VA - `0x60000000`); no `.text` patch and no T-table/CamShadow edit; power-off restores stock. Kernel interface `0x7E66` (`QUERY 0x100`, `CHECK 0x101`, `APPLY 0x200|mask`, `RESTORE 0x300|bits`) uses 17 firmware anchors, 11 run-time guards, `stop_machine()`, cache maintenance and read-back rollback. The PoC uses service-mode login, SHA-256 checks of 21 memory blocks and read-back.
- Limitations/cautions: A7R III 3.10 only, not independently verified here, not portable by address. Service login itself writes camera logs (`/setting/.hasp`, possibly `.etools`), so even the PoC writes some Flash. PDAF-pixel and defective-pixel interpolation remain enabled; BULB/LENR RAWs are 12-bit. Live view uses some of the same switches; hot pixels are kept when Lim28 is bypassed; PGA bypass can lower white point to ~16223..16383 (pink/magenta highlights; white level ~16200 at ISO 640). R3 warns: only Lim28/SHD values 0 and 1 are safe (SHD=2 forces lens correction on; Lim28 `0x10`/`0x20` writes uninitialized stack data in emulation); never write MXCM backup record `0x3014d` (memory `0x64338800`) and do not patch table T or other Backup records because CamShadow can write them back to Flash.

### R3 3.10 five-byte table (reference; not M3 addresses)
| Bit | Name | R3 VA | Stock | Bypass | Meaning |
|---|---|---|---:|---:|---|
| `0x01` | PGA | `0x646435f5` | `0x00` | `0x10` | high byte of gain halfword `0x646435f4` (133/128 -> unity `0x1000`) |
| `0x02` | Lim28 | `0x6466167b` | `0x00` | `0x01` | option block +1: skip spatial clamp (Star Eater) |
| `0x04` | SHD | `0x6466167d` | `0x00` | `0x01` | option block +3: skip lens shading |
| `0x08` | LGA | `0x6466167a` | `0x00` | `0x01` | option block +0: skip left/right half gain |
| `0x10` | MXCM | `0x6435778c` | `0x14` | `0x00` | PDAF crosstalk descriptor mode count; 0 = no mode matches |

### A7M3 4.03 offline findings (SHA256 e1b0f84e...; base `0x635c6000`)
- Homologous option block: source `0x64689dc6` (8 bytes), per-job copy `0x64689db7`; GOT slots `0x64758100` -> source and `0x64758c00` -> copy. Copy routine `0x639c99e0`. Offsets match R3: +0 LGA, +1 Lim28, +3 SHD. Static file bytes are zero (runtime BSS).
- **Lim28 (strongest homology)**: source byte `0x64689dc7` (`+1`, copy `0x64689db8`). Read chain `0x639ca724` (16-byte exact R3 anchor match) -> `0x639cd130`/`0x639ccce8` -> `0x639cb4b8` (stores option byte to request `+0x34`); `0x639cbd20` masks low nibble: `1` returns off (bypass), `2` forces on; high nibble `1`/`2` takes the separate shortcut path (matching R3's unsafe `0x10`/`0x20` warning). Table T shadow `0x646233a6` (slot `0x64755088`) has R3's documented offsets `+0x30/+0x32`, `+0x75..+0x77`, `+0x7d..+0x7f`, `+0x1d0..+0x1ec`; M3 DFE ImgSrsw register wrappers at `0xa5f04..0xa5f1c`. Evidence: static code/data homology confirmed; pixel effect/hardware `+0xa5f00` write inferred only.
- **PGA**: gain halfword `0x64645bbc`, high byte `0x64645bbd` (`0x00 -> 0x10`). R3 anchor matches M3 `0x63bf2000`; slot `0x64759f80`; second gain halfword `0x64645bc4` exists (not target). Static confirmed location/semantics.
- **SHD**: source byte `0x64689dc9` (`+3`, copy `0x64689dba`); read function `0x639c9a64` exact R3 anchor; option byte propagated via `0x639b6550`/`0x639b15a0` into SHD job param `+0x74`; DFE ImgShd wrappers `0xa5504..0xa57ac`. Static strong homology; exact value interpretation inferred.
- **LGA**: source byte `0x64689dc6` (`+0`, copy `0x64689db7`); read function `0x639c99fc` -> `0x63d4886c`, which maps option values 0 and 1 both to field0=0 and value 2 to field0=1 (feeds bit0 of DFE `+0xa3e00`). Source byte +0 is also read by `0x639a9468` with a nonzero branch. So M3 LGA value semantics differ/need verification: do not assume `0x01` bypasses LGA on M3.
- **MXCM**: descriptor `0x64359fc0` (BSS, built at runtime by constructor `0x6396bfa0`: count `0x14` at `[0]`, `0x03/0x03/0x00` at `[1..3]` + 7 table pointers; init `0x6399e258`; selector `0x6399dbe8` uses `[0]` as mode count). Bypass `0x14 -> 0x00`; must guard full 31-byte tail. Backup record pointer `0x6433b040` (slot `0x6475e440`), force switch `+0x90` `0x6433b0d0`; never write it.
- **S3 relation**: S3 byte `0x64340d14` is under DFENR/base `0x6433f8e0`, not the option block `0x64689dc7`/copy `0x64689db8`, table T, or DFE Srsw path. S3's persistent clipping fingerprint is consistent with S3 having toggled a separate DFENR predicate path; static inference only until a Lim28 A/B test.
- **Flash/CamShadow**: M3 has CamShadow/Backup code and a backup-shadow pointer list at `0x64707ec8` (slot `0x6475dfd0`) containing T shadow `0x646233a6`, MXCM record `0x6433b040`, and DFENR base `0x6433f8e0`. The five M3 candidate bytes are outside that list (plain BSS/runtime structures), but static analysis cannot prove absence of every write-back path; keep "no Flash write" redline, strict live guards/readback, no backup-record/T writes, and no debug-command invocation (`S_*_ONOFF` handlers only write request-context bytes).
- **Next step (not executed)**: read-only probe first (exact hash + live option/copy, PGA, MXCM tail, T pointer, guards), then a minimum single-byte Lim28 A/B (`0x64689dc7` `00 -> 01`, restore `00`) with matched darks/flats/star field and FFT/neighbor/PSF analysis vs stock and S3; defer SHD/LGA until value semantics are resolved. No device ELF or camera action in this report.
