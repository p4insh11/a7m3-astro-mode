#!/bin/sh
# Fixed command arguments only. The modules themselves perform signature/source guards.
case "$1" in
 med_on) tag=a7m3_d17_lcd; path=/tmp_network/e25_med_on.ko; action=on;;
 med_off) tag=a7m3_d17_lcd; path=/tmp_network/e25_med_off.ko; action=off;;
 high_on) tag=a7m3_d18_high; path=/tmp_network/e25_high_on.ko; action=on;;
 high_off) tag=a7m3_d18_high; path=/tmp_network/e25_high_off.ko; action=off;;
 *) exit 3;;
esac
latest() {
 dmesg | /bin/busybox grep "$tag:" | { line=; while IFS= read -r x; do line="$x"; done; printf '%s\n' "$line"; }
}
before=$(latest)
/sbin/insmod "$path"
after=$(latest)
printf '%s\n' "$after"
if [ -z "$after" ] || [ "$after" = "$before" ]; then
 echo E25_WORKER_NO_FRESH_LOG
 exit 3
fi
case "$action:$after" in
 on:*"$tag: PATCH_OK changed stage=5;"*) exit 0;;
 off:*"$tag: RESTORE_OK changed stage=0;"*|off:*"$tag: RESTORE_OK already stage=0;"*) exit 0;;
 on:*"$tag: PATCH_REFUSED"*"no write") exit 5;;
 on:*"$tag: PATCH_REFUSED"*) exit 2;;
 on:*"$tag: PATCH_OK already"*) exit 2;;
 on:*"$tag: PATCH_STOP"*" start=0 "*) exit 4;;
 *) exit 3;;
esac
