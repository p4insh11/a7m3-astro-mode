#!/bin/sh
# No write-capable module. Only R1 read-only stock signature probe.
[ "$1" = probe ] || exit 3
latest() {
 dmesg | /bin/busybox grep 'a7m3_r1_probe:' | { line=; while IFS= read -r x; do line="$x"; done; printf '%s\n' "$line"; }
}
before=$(latest)
/sbin/insmod /tmp_network/e24b_r1_probe.ko
after=$(latest)
printf '%s\n' "$after"
[ -n "$after" ] && [ "$after" != "$before" ] || exit 3
case "$after" in *'a7m3_r1_probe: STOCK_MATCH 96 bytes'*) exit 0;; *) exit 3;; esac
