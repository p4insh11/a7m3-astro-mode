# Lim28 single-byte experimental kernel modules (offline only)

A7M3 4.03 av-cam RAM candidate: source option byte VA `0x64689e01` (stock `00`, write `01` to request Lim28 zero mode). The RTOS copy at `0x64689db8` is overwritten by the 8-byte copy from `0x64689e00` and is never written. The neighboring source bytes `0x64689e00` (LGA) and `0x64689e03` (SHD) are guarded and untouched.

Structure mirrors `tools/r4_bulb14/`: two separate self-rejecting modules (`a7m3_lim28_on.ko`, `a7m3_lim28_off.ko`) built against the exact 4.03 `av-cam.bin` SHA-256, `probe_kernel_read` before/after window checks, a single guarded `strb` with ARM Linux 3.0 `__ex_table` fixup (`guarded_store8`), DSB + data-cache clean + I-cache maintenance, `stop_machine` + `on_each_cpu`, and `return -125` so neither module stays loaded. No file/device IO.

Build (local exact stock image only, no device access):

```sh
python3 tools/lim28_kmod/build.py --experimental /path/to/av-cam.bin /tmp/lim28_kmod_build
python3 -m unittest discover -s tests/lim28_kmod -v
```

**OFFLINE ONLY:** these artifacts are not authorized for camera loading until the S4 writeback, cross-core/RTOS synchronization, idle-window and recovery gates in `research/a7m3-403/star_eater/S4_*.md` are independently closed. Never load while exposing, during card write, or expecting Linux readback to prove RTOS adoption. RAM-only means power-cycle clears the change. See `research/a7m3-403/star_eater/S5_LIM28_KMOD.md`.
