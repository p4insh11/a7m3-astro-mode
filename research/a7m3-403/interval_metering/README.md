# M0 — Interval metering investigation (4.03)
2026-12-26. Offline only. Exact symptom not yet specified: could be AE updates in changing light, intermittent exposure error at fixed light, or difference between interval and normal shutter. Don't assume all are one bug or that every model has it.

## Official reference
ILCE-7M3 built-in interval capture exists since 3.00; Sony documents AE tracking sensitivity and other interval options: https://helpguide.sony.net/ilc/1720/v1/zh-cn/contents/TP0002340483.html . A low tracking setting intentionally reacts slowly. This is not evidence of a firmware defect.

## Firmware observations
Input live-dumped 4.03 `/usr/lib/libObj.so`, SHA256 14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e, ARM ELF32 stripped, .text 0x107a10..0xd2e5d8. 4.04 libObj SHA256 1117453a969c9dedeb9bf6b006514fd9c2644a79085590a797189df109d64d23 differs; do not reuse these offsets on 4.04. All offsets below ELF-relative, not live addresses.
- UI layer viewUnified7.so: cmnViewSettingNodeRootIntervalAETracking; viewUnified2/3.so contains interval model wrapper. Camera object contains native interval AE LOCK/TRACKING enum names and distinct SET/ACT parameters.
- `trace_interval.py` maps confirmed PIC cross-references, see `interval_trace.txt`.
- At 0x70b978..0x70ba20, the model reads/validates parameter 0x030a then converts it and prepares another message. Error string at 0x70b9c2 and 0x70b9f4: aeTrackingSensibility. Exact enum mapping not decoded.
- 0x004abf54, 0x004ebdbc: set interval AE mode logs. 0x00ae6830 passes literal 0x410f to message converter 0x00aced80; 0x00ae6846 sends message, error log at 0x00ae6854. This gives model -> object -> lower camera communication path.
- 0x00a381d0 logs Sgate1 End Judge; 0x00a3825e logs WAIT LOCK_COMP. In this branch at 0x00a381e0 it calls 0x00b0a6dc which reads mutex-protected field +0x18, then changes a wait flag through 0x00b0aa76 (+0x1bc). It checks another state through 0x00b0aad8 (+0x1fc), and changes another wait flag through 0x00b0aab6 (+0x1dc). In a success path it constructs a short message with 0x404c. Distinct state strings m_IsIntervalRecStartLockWait at 0x00b0a31c, m_IsIntervalRecStartReleaseStateWait at 0x00b0a334. Exact semantics of each field and whether this is AE, AF or general camera lock are unconfirmed. Do not bypass WAIT_LOCK_COMP or force state.
- RTOS also contains SET_AELock_MODE, SET_S1AELock log strings. Need map object API/message to RTOS parameter and per-frame exposure scheduling. Earlier S2 power-save branches are not demonstrated metering causes.

## Diagnostic plan before any write
Separate built-in interval vs external release cable and constant vs variable light.
- For reproducible constant DC light, stable tripod, fixed manual lens/focus and white balance, A mode fixed aperture/ISO, exposure compensation fixed. Compare 12–20 automatic interval frames (AE tracking high and low separately), 12–20 ordinary single-shot frames (same interval with remote, if available), and M fixed-exposure baseline. Avoid flickering light sources, disable anti-flicker for controlled comparison, keep R4/S3 off. Record actual firmware, interval duration, shutter mode, settings, and how bug manifests.
- For tracking errors, use slow controlled illumination changes while keeping subject unchanged; evaluate exposure EV from EXIF and median linear RAW under each condition. Count occasional outliers, alternating exposure, lag, and whether actual DN disagrees with metadata.
- If problem only occurs with external shutter, prioritize S1/S2 release and meter wake sequence, not built-in interval state machine. If problem only occurs in built-in mode, pursue per-shot AE update vs lock/standby state. If M fixed exposure varies, investigate aperture or shutter/lighting first.
- Obtain actual symptom or sample before live testing or selecting a patch. Trace remains useful offline; no module generated or deployed.

## M1 — end-to-end AE command mapping (2026-12-26)
Exact verified Linux and RTOS images; see trace_m1.py and M1_trace.txt. Linux 0xae6830 -> 0xaced80 -> TBH 0xacfbc4 -> GOT 0x1271774 -> converter 0xab5a70. Incoming message IDs 0x76ec/0x75e6; value IDs 0x59a/0x59b map to payload byte 0/1. Exact meanings are not yet assigned. RTOS av-cam (base 0x635c6000) table 0x64739ca0:

| Message ID | table entry | Thumb handler | field |
|---|---|---|---|
| 0x410f SET_CAP_AE_SMOOTHING | 0x6473abc0 | 0x63be0b91 | 0x645fffa4 |
| 0x4133 SET_INTERVAL_REC_EXEC_STATE | 0x6473add0 | 0x63be0679 | 0x645ff85c |
| 0x40a8 SET_AELock_MODE | 0x6473a5a0 | 0x63be1d35 | 0x645ff9d9 |
| 0x40d5 SET_S1AELock | 0x6473a850 | 0x63be259d | 0x645ffa08 |

Capture context at 0x63b9aac4..0x63b9aaf2 copies S1 and smoothing fields to +0x418 and +0xb49; independent override bytes (0x6468e7c7, 0x6468e76f) override using value minus one when nonzero. No override will be used for M1. Important negative result: the apparent per-frame consumer at 0x63b0862e uses base 0x6433dc40 (GOT 0x6475538c), not the command state base 0x645ff774. Linkage remains unproven; matching field offsets alone are not proof. Do not modify either block.

M1 module tools/m1_ae_probe compiled with runtime immutable signatures, pointer checks, double snapshot, and self-rejection. Logs 5 bytes at smoothing+0..4 (only proven smoothing mode byte is identified; remaining fields unassigned), AE lock, S1 lock, interval execution, overrides and previous Tv latch. No target writes or MMIO. See [D1/M1 Windows procedure](../../../docs/A7M3_403_D1_M1_TEST.md). Post-sequence snapshots cannot establish transient per-frame AE behavior; use RAW/EXIF time series and symptom description. Actual bug root cause unconfirmed; no write patch. This supersedes the previous M0 statement that no module exists.

## M1 hardware baseline — 2026-12-26
t=123.101971, MATCH exec=00000000 ae_lock=00 s1_lock=00000002 smoothing=00,00,00,00,00 s1_override=00 smooth_override=00 Tv_latched=fffe. Signature gates and sampling passed; module self-rejected as intended. This is an idle/service snapshot. 2 in S1 state is not established as a defect. Next use RAW/EXIF sequences and M1 post-sequence logs per manual.
