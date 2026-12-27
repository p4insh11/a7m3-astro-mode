# E1 + U19 — one combined menu discovery / playback regression

4.03 only. Current U17 and D18 restored; ensure stock display, no other experimental patches, sleep disabled or 30 min. First shoot one colorful JPEG with camera in stock state, play it once to see the reference. Mode 2 playback (photo pixels original, UI red) is pending: old tests had empty SD. Full-screen Mode 1 not part of this run.

## Windows

Copy tools/e1_menu_probe/e1_probe.sh and existing tools/u12_panel_state/u16_fast_ui.sh to C:\A7M3. Keep LF. Connect camera MSC and run:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
Platform >:
```text
push e1_probe.sh /tmp_network/e1_probe.sh
push u16_fast_ui.sh /tmp_network/u16_fast_ui.sh
shell
```
BusyBox:
```sh
/bin/busybox sh /tmp_network/e1_probe.sh SERVICE > /tmp_network/e1.log 2>&1
cat /tmp_network/e1.log
ls -l /tmp_network/u13.sig /tmp_network/u13.log
```
Only E1_END SERVICE with no STOP means E1 initial snapshot successful. If either U13 artifact absent because power cycled, choose COLD. Do not fabricate logs. If SERVICE STOP, send e1.log, don't proceed.

## One scheduled combined run

Same boot:
```sh
/bin/busybox sh /tmp_network/e1_probe.sh BATCH </dev/null >>/tmp_network/e1.log 2>&1 &
```
New boot only, instead:
```sh
/bin/busybox sh /tmp_network/e1_probe.sh COLD </dev/null >>/tmp_network/e1.log 2>&1 &
```
Immediately start stopwatch, Ctrl+C, exit. In COLD, first 70s are U13 read-only verification: 0–40 LCD, 40–60 EVF, 60–70 LCD (keep LCD afterward). Then follow second timing column; do not run both commands. Camera display must remain active.

| BATCH time | COLD time | Action |
|---|---|---|
| 0–35 | 70–105 | LCD, observe UI red / live view original |
| 40–65 | 110–135 | MENU, change selected tab once, no setting changes, keep MENU active |
| 65–95 | 135–165 | Playback the actual colorful photo, keep playback until 95s, compare photo area separately from UI; optionally enlarge playback |
| 95–105 | 165–175 | Exit playback, magnify live view, exit magnify |
| 105–113 | 175–183 | EVF, observe original |
| 113–140 | 183–210 | LCD, red then automatic restoration. At end revisit same photo and compare original |

E1 captures SERVICE before launch, MENU at approximately 50s + optional 70s, PLAYBACK ~75s + sample duration + optional 70s, FINAL after U16 exits. U19 reuses unchanged U16 medium tint and automatic restore, 90s active window. No new imaging writes, E1 itself reads only. If test stops early, don't force further changes. If abnormal display, get logs if accessible, confirm no card write then normal power off/restart.

## Retrieve once

BATCH wait 145s / COLD 215s after start. Re-enter serviceshell, then shell:
```sh
cat /tmp_network/e1.log
cat /tmp_network/u19.log
ls -l /tmp_network/e1.raw /tmp_network/u16.samples
```
Expect E1_BATCH_END and U16_END/STOCK_PAIR_OK. Each successful E1 capture 94856 bytes; four =379424 bytes. If a capture failed, retain partial log/raw and do not repeat blindly. U19 samples count varies with panel transitions. Ctrl+C back >:
```text
pull /tmp_network/e1.log e1.log
pull /tmp_network/e1.raw e1.raw
pull /tmp_network/u19.log u19.log
pull /tmp_network/u16.samples u19.samples
exit
```
Place files in A7M3 test; report whether actual photo colors stayed original, UI red, and EVF original. Only if COLD U13 failed, also retrieve u13.log. No new RAW or repeated D18 requested.

Limitations: E1 checks four exact code windows, runtime path/map/range for every read and BSS boundary, snapshots fixed static menu data blocks (~95KB/state) with no indirect-pointer reads. E1 data local only; no GitHub upload. Mode 2 uses prior U16 experimental external dirty/RGBA writes and same-boot protection. The timing is approximate and additional E1 reads may influence latency. E1 snapshot layout and shell/Python syntax verified locally only; no device run yet. A returned candidate is not proof of active root or permission to write.
