#!/bin/sh
# Commands and paths are fixed, modules must guard the source before writing.
case "$1" in
 bulb_on) feature=BULB; tag=a7m3_bulb14; path=/tmp_network/a7m3_bulb14_on.ko; action=on;;
 bulb_off) feature=BULB; tag=a7m3_bulb14; path=/tmp_network/a7m3_bulb14_off.ko; action=off;;
 lim28_on) feature=LIM28; tag=a7m3_lim28; path=/tmp_network/a7m3_lim28_on.ko; action=on;;
 lim28_off) feature=LIM28; tag=a7m3_lim28; path=/tmp_network/a7m3_lim28_off.ko; action=off;;
 *) exit 3;;
esac
if [ ! -s "$path" ]; then
 printf 'E25_STOP_%s_ASSET_MISSING\n' "$feature"
 exit 2
fi
latest() {
 dmesg | /bin/busybox grep -F "$tag:" | { line=; while IFS= read -r x; do line="$x"; done; printf '%s\n' "$line"; }
}
before=$(latest)
# R4 self-rejects with -125. Only a fresh, matching kernel receipt counts.
/sbin/insmod "$path"
after=$(latest)
printf '%s\n' "$after"
if [ -z "$after" ] || [ "$after" = "$before" ]; then
 printf 'E25_STOP_%s_NO_FRESH_LOG\n' "$feature"
 exit 3
fi
receipt=${after#*"$tag: "}
case "$feature:$action:$receipt" in
 'BULB:on:PATCH_OK changed 96-byte verified; experimental'|\
 'BULB:off:RESTORE_OK changed 96-byte verified; experimental'|\
 'BULB:off:RESTORE_OK already 96-byte verified; experimental'|\
 'LIM28:on:PATCH_OK changed target 00->01 8-byte window verified; experimental'|\
 'LIM28:on:PATCH_OK already target 01->01 8-byte window verified; experimental'|\
 'LIM28:off:RESTORE_OK changed target 01->00 8-byte window verified; experimental'|\
 'LIM28:off:RESTORE_OK already target 00->00 8-byte window verified; experimental')
  printf 'E25_%s_LINUX_READBACK_ONLY_RTOS_UNVERIFIED\n' "$feature"
  exit 0;;
 *) printf 'E25_STOP_%s_RECEIPT\n' "$feature"; exit 3;;
esac
