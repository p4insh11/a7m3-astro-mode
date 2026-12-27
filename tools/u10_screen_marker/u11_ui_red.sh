#!/bin/sh
# ILCE-7M3 4.03; U9e same boot only. U11: UI-only low red trial.
# One aligned local filter word; never write the effective cache or dirty flags.
trap '' HUP
P=/proc/163/mem
T=/tmp_network/u11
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
write_word() {
    # Open existing object read/write without truncation; dd sees only stdout.
    ( /bin/busybox dd if="$1" bs=4 seek="$3" count=1 >&3 ) 3<>"$2"
}
sample() {
    echo "SAMPLE $1"; cat /proc/uptime
    /bin/busybox dd if="$P" bs=4 skip=243275 count=3 >>"$T.samples" 2>/dev/null
}
restore() {
    check && read32 243275 1 || { echo RESTORE_STOP_ID; return 1; }
    if is "$T.white"; then echo RESTORE_ALREADY; return 0; fi
    is "$T.mark" || { echo RESTORE_STOP_COLOR; return 1; }
    write_word "$T.white" "$P" 243275 &&
    read32 243275 1 && is "$T.white" || { echo RESTORE_FAILED; return 1; }
    echo RESTORE_OK
    sample RESTORED
}
printf '\250\072\011\000' > "$T.singleton"
printf '\320\330\016\000' > "$T.link"
printf '\110\052\202\007\000\000\000\000\222\254\237\344' > "$T.header"
printf '\320\052\202\007' > "$T.node"
printf '\377\377\377\377' > "$T.white"
printf '\200\020\020\377' > "$T.mark"
printf '\377\377\377\377\377\377\377\377' > "$T.stockpair"
if ! /bin/busybox cmp -s "$T.white" "$T.white" || /bin/busybox cmp -s "$T.white" "$T.mark"; then
    echo STOP_CMP; exit 1
fi
# Verify four-byte seek/stdout behavior on a disposable tmpfs file.
printf 'ABCD1234EFGH' > "$T.io"
printf 'ABCD\200\020\020\377EFGH' > "$T.expect"
if ! write_word "$T.mark" "$T.io" 1 || ! /bin/busybox cmp -s "$T.io" "$T.expect"; then
    echo STOP_IO_SELFTEST; exit 1
fi
printf 'ABCD\377\377\377\377EFGH' > "$T.expect"
if ! write_word "$T.white" "$T.io" 1 || ! /bin/busybox cmp -s "$T.io" "$T.expect"; then
    echo STOP_IO_RESTORE_SELFTEST; exit 1
fi
echo IO_SELFTEST_OK
stock() { check && read32 243275 2 && is "$T.stockpair"; }
stock || { echo STOP_PREFLIGHT_STOCK_PAIR; exit 1; }
echo PRECHECK_OK; cat /proc/uptime
/bin/busybox sleep 40 || exit 1
stock || { echo STOP_CHANGED; exit 1; }
: >"$T.samples"
sample BASELINE || exit 1
echo RED_BEGIN
if ! write_word "$T.mark" "$P" 243275; then
    echo RED_WRITE_FAILED; restore; exit 1
fi
if ! read32 243275 1 || ! is "$T.mark"; then
    echo RED_READBACK_FAILED; restore; exit 1
fi
echo RED_WRITE_OK
sample RED_INITIAL
/bin/busybox sleep 25
if check; then sample MENU; fi
/bin/busybox sleep 20
if check; then sample LCD1; fi
/bin/busybox sleep 20
if check; then sample EVF; fi
/bin/busybox sleep 20
if check; then sample LCD2; fi
restore || exit 1
/bin/busybox sleep 25
if check; then sample RESTORE_AFTER_MENU; fi
/bin/busybox sleep 20
if check; then sample RESTORE_AFTER_LCD; fi
if stock; then echo STOCK_PAIR_OK; else echo STOCK_PAIR_NOT_CONFIRMED; fi
echo U11_END
