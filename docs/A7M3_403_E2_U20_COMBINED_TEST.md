# E2 + U20 — one combined menu discovery / playback regression

4.03 only. U19 restore was unconfirmed: first normal power off/on after card activity stops. Ensure stock display, no other experimental patches, sleep disabled or 30 min. First shoot one colorful JPEG with camera in stock state, play it once to see the reference. Historical test objective: confirm photo pixels original with UI red using a populated SD card. Full-screen Mode 1 not part of this run.

## Windows

Copy tools/e1_menu_probe/e2_probe.sh and tools/u12_panel_state/u20_playback_ui.sh to C:\A7M3. Keep LF. Connect camera MSC and run:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
Platform >:
```text
push e2_probe.sh /tmp_network/e2_probe.sh
push u20_playback_ui.sh /tmp_network/u20_playback_ui.sh
shell
```
BusyBox:
```sh
/bin/busybox sh /tmp_network/e2_probe.sh SERVICE > /tmp_network/e2.log 2>&1
cat /tmp_network/e2.log
ls -l /tmp_network/u13.sig /tmp_network/u13.log
```
Only E2_END SERVICE with no STOP means E2 initial snapshot successful. Use COLD after the required reboot. BATCH is reserved for a future same-boot run with verified U13 evidence. Do not fabricate logs. If SERVICE STOP, send e2.log, don't proceed.

## One scheduled combined run

Same boot:
```sh
/bin/busybox sh /tmp_network/e2_probe.sh BATCH </dev/null >>/tmp_network/e2.log 2>&1 &
```
New boot only, instead:
```sh
/bin/busybox sh /tmp_network/e2_probe.sh COLD </dev/null >>/tmp_network/e2.log 2>&1 &
```
Immediately start stopwatch, Ctrl+C, exit. In COLD, first 70s are U13 read-only verification: 0–40 LCD, 40–60 EVF, 60–70 LCD (keep LCD afterward). Then follow second timing column; do not run both commands. Camera display must remain active.

| BATCH time | COLD time | Action |
|---|---|---|
| 0–35 | 70–105 | LCD, observe UI red / live view original |
| 40–65 | 110–135 | MENU, change selected tab once, no setting changes, keep MENU active |
| 65–95 | 135–165 | Playback the actual colorful photo, keep playback until 95s BATCH / 165s COLD, compare photo area separately from UI; optionally enlarge playback |
| 95–105 | 165–175 | Exit playback, magnify live view, exit magnify |
| 105–113 | 175–183 | EVF, observe original |
| 113–140 | 183–210 | LCD, red then automatic restoration. At end revisit same photo and compare original |

E2 captures SERVICE before launch, MENU at approximately 50s + optional 70s, PLAYBACK ~75s + sample duration + optional 70s, FINAL after U20 exits. U20 reuses U16 medium tint with revised heap-coverage and process-epoch guards and automatic restore, 90s active window. No new imaging writes, E2 itself reads only. If test stops early, don't force further changes. If abnormal display, get logs if accessible, confirm no card write then normal power off/restart.

## Retrieve once

BATCH wait 145s / COLD 215s after start. Re-enter serviceshell, then shell:
```sh
cat /tmp_network/e2.log
cat /tmp_network/u20.log
ls -l /tmp_network/e2.raw /tmp_network/u20.samples
```
Expect E2_BATCH_END and U20_END/STOCK_PAIR_OK. Each successful E2 capture 4656 bytes; four =18624 bytes. If a capture failed, retain partial log/raw and do not repeat blindly. U20 samples count varies with panel transitions. Ctrl+C back >:
```text
pull /tmp_network/e2.log e2.log
pull /tmp_network/e2.raw e2.raw
pull /tmp_network/u20.log u20.log
pull /tmp_network/u20.samples u20.samples
exit
```
Place files in A7M3 test; report whether actual photo colors stayed original, UI red, and EVF original. Only if COLD U13 failed, also retrieve u13.log. No new RAW or repeated D18 requested.

Limitations: E2 checks six exact code windows, runtime path/map/range for every read and BSS boundary, snapshots fixed root/children/property descriptors (4656 bytes/state) with no indirect-pointer reads. E2 data local only; no GitHub upload. U20 subsequently passed the device run; see A7M3_403_MODE2_ACCEPTANCE.md. The previous 0x403000 heap extent is now accepted only when the same verified object range exists; precise pointer and object guards remain. If any guard fails, do not force a write. Mode 2 uses experimental external dirty/RGBA writes and same-boot protection. The timing is approximate and additional E2 reads may influence latency. E2 snapshot layout and shell syntax verified locally only; device run subsequently passed (2026-12-27). A returned candidate is not proof of active root or permission to write.
