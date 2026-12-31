# Lim28 kernel module offline checks

Host-only checks for `tools/lim28_kmod/` artifacts. No camera, no insmod, no device operations.

```sh
python3 -B -m unittest discover -s tests/lim28_kmod -v
```

- `a7m3_lim28_on.ko` / `a7m3_lim28_off.ko`: built artifacts (see `SHA256.txt`).
- `test_lim28_kmod.py`: SHA256/size records, ELF sections/relocations/undefined symbols, `.gnu.linkonce.this_module` layout, `.modinfo` vermagic, `.fixup`/`__ex_table` STRB wiring, embedded 8-byte stock/patched window constants, no copy-address or IO symbols, self-reject `-125`, ON/OFF constant swap, log markers, source/I/O guards, and host simulation of ON/OFF/already/refused/failed/rollback-not-rewritten behavior.
- Build with `python3 tools/lim28_kmod/build.py --experimental /path/to/av-cam.bin <out-dir>` using the exact stock image SHA-256 `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`.

**OFFLINE ONLY:** these modules are not authorized for camera loading while the S4 CamShadow writeback, idle-window, cross-core/RTOS synchronization and recovery gates remain open. Linux readback does not prove RTOS adoption.
