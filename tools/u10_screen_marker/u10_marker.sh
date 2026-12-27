#!/bin/sh
# ILCE-7M3 4.03; U9e same boot only. Experimental one-byte UI RAM marker.
trap '' HUP
P=/proc/163/mem
T=/tmp_network/u10
read32() {
    /bin/busybox dd if="$P" of="$T.cur" bs=4 skip="$1" count="$2" 2>/dev/null
}
is() { /bin/busybox cmp -s "$T.cur" "$1"; }
check() {
    [ -s /tmp_network/u9e_states.raw ] &&
    [ "$(cat /proc/163/comm 2>/dev/null)" = im.elf ] &&
    /bin/busybox grep -q '^078c8000-07907000 rw-p 00000000' /proc/163/maps &&
    /bin/busybox grep -Eq '^00016000-00[23][0-9a-f]{2}000 rw-p.*\[heap\]' /proc/163/maps &&
    read32 31665316 1 && is "$T.singleton" &&
    read32 243249 1 && is "$T.link" &&
    read32 243252 3 && is "$T.header" &&
    read32 243260 1 && is "$T.node"
}
sample() {
    /bin/busybox dd if="$P" bs=4 skip=243275 count=3 >>"$T.samples" 2>/dev/null
}
restore() {
    check && read32 243275 1 || { echo RESTORE_STOP_ID; return 1; }
    if is "$T.white"; then echo RESTORE_ALREADY; return 0; fi
    is "$T.mark" || { echo RESTORE_STOP_COLOR; return 1; }
    /bin/busybox dd if="$T.off" of="$P" bs=1 seek=973102 count=1 conv=notrunc &&
    read32 243275 1 && is "$T.white" || { echo RESTORE_FAILED; return 1; }
    echo RESTORE_OK
    sample
}
printf '\250\072\011\000' > "$T.singleton"
printf '\320\330\016\000' > "$T.link"
printf '\110\052\202\007\000\000\000\000\222\254\237\344' > "$T.header"
printf '\320\052\202\007' > "$T.node"
printf '\377\377\377\377' > "$T.white"
printf '\377\377\200\377' > "$T.mark"
printf '\200' > "$T.on"
printf '\377' > "$T.off"
if ! /bin/busybox cmp -s "$T.white" "$T.white" || /bin/busybox cmp -s "$T.white" "$T.mark"; then
    echo STOP_CMP; exit 1
fi
check && read32 243275 1 && is "$T.white" || { echo STOP_PREFLIGHT; exit 1; }
echo PRECHECK_OK
/bin/busybox sleep 40 || exit 1
check && read32 243275 1 && is "$T.white" || { echo STOP_CHANGED; exit 1; }
: >"$T.samples"
sample || exit 1
echo MARKER_BEGIN
if ! /bin/busybox dd if="$T.on" of="$P" bs=1 seek=973102 count=1 conv=notrunc; then
    echo MARKER_WRITE_FAILED
    restore
    exit 1
fi
if ! read32 243275 1 || ! is "$T.mark"; then
    echo MARKER_READBACK_FAILED
    restore
    exit 1
fi
echo MARKER_WRITE_OK
sample
/bin/busybox sleep 15
if check; then sample; fi
/bin/busybox sleep 30
if check; then sample; fi
restore
echo U10_END
