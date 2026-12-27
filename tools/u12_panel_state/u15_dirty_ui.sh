#!/bin/sh
# ILCE-7M3 4.03; U13 same boot only. U15: per-panel UI tint + native Node dirty bit.
# Experimental local filter plus native dirty bit; never write effective cache or global flag.
trap '' HUP
P=/proc/163/mem
T=/tmp_network/u15
read32() {
    /bin/busybox dd if="$P" of="$T.cur" bs=4 skip="$1" count="$2" 2>/dev/null
}
is() { /bin/busybox cmp -s "$T.cur" "$1"; }
check() {
    [ -s /tmp_network/u13.sig ] &&
    /bin/busybox grep -q '^U13_END$' /tmp_network/u13.log &&
    [ "$(cat /proc/163/comm 2>/dev/null)" = im.elf ] &&
    /bin/busybox grep -q '^065d8000-077cd000 r-xp 00000000 .* /usr/lib/libObj.so$' /proc/163/maps &&
    /bin/busybox grep -q '^077d5000-078c8000 rw-p 011f5000 .* /usr/lib/libObj.so$' /proc/163/maps &&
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
    /bin/busybox dd if="$P" bs=4 skip=243275 count=3 >>"$T.samples" 2>/dev/null &&
    /bin/busybox dd if="$P" bs=4 skip=243262 count=1 >>"$T.samples" 2>/dev/null &&
    /bin/busybox dd if="$P" bs=4 skip=31665291 count=1 >>"$T.samples" 2>/dev/null
}
dirty_valid() { read32 243262 1 && ( is "$T.flag2" || is "$T.flag3" ); }
dirty() {
    check && dirty_valid || { echo STOP_DIRTY_VALUE; return 1; }
    if is "$T.flag2"; then
        # Re-read exact expected word before changing only bit0. Native owns clearing it.
        read32 243262 1 && is "$T.flag2" || { echo DIRTY_MOVED; return 1; }
        write_word "$T.flag3" "$P" 243262 || return 1
    fi
    dirty_valid || { echo STOP_DIRTY_READBACK; return 1; }
    echo DIRTY_REQUESTED
}
restore() {
    check && read32 243275 1 || { echo RESTORE_STOP_ID; return 1; }
    if is "$T.white"; then echo RESTORE_ALREADY; dirty; return $?; fi
    is "$T.mark" || { echo RESTORE_STOP_COLOR; return 1; }
    write_word "$T.white" "$P" 243275 &&
    read32 243275 1 && is "$T.white" || { echo RESTORE_FAILED; return 1; }
    echo RESTORE_OK
    dirty || { echo RESTORE_REFRESH_UNCONFIRMED; return 1; }
    sample RESTORED
}
printf '\250\072\011\000' > "$T.singleton"
printf '\320\330\016\000' > "$T.link"
printf '\110\052\202\007\000\000\000\000\222\254\237\344' > "$T.header"
printf '\320\052\202\007' > "$T.node"
printf '\377\377\377\377' > "$T.white"
printf '\200\020\020\377' > "$T.mark"
printf '\002\000\000\000' > "$T.flag2"
printf '\003\000\000\000' > "$T.flag3"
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
printf '\372\261\043\170\001\053\012\320\002\323\002\053' > "$T.sigexpected"
printf '\001' > "$T.lcd"
printf '\002' > "$T.evf"
physical_check() {
    /bin/busybox dd if=/dev/mem of="$T.sig" bs=4 skip=14344189 count=3 2>/dev/null &&
    /bin/busybox cmp -s "$T.sig" "$T.sigexpected"
}
panel() {
    /bin/busybox dd if=/dev/mem of="$T.state" bs=1 skip=73733469 count=1 2>/dev/null || return 1
    if /bin/busybox cmp -s "$T.state" "$T.lcd"; then echo LCD
    elif /bin/busybox cmp -s "$T.state" "$T.evf"; then echo EVF
    else return 1; fi
}
apply() {
    # Guard identity and expected old value, then confirm panel again immediately.
    check && physical_check && dirty_valid && read32 243275 1 || return 1
    if ! is "$T.white" && ! is "$T.mark"; then echo STOP_COLOR; return 1; fi
    [ "$(panel)" = "$1" ] || { echo PANEL_MOVED; return 2; }
    case "$1" in LCD) target="$T.mark";; EVF) target="$T.white";; *) return 1;; esac
    if ! is "$target"; then
        write_word "$target" "$P" 243275 && read32 243275 1 && is "$target" || return 1
    fi
    dirty || return 1
    echo "APPLIED $1"; sample "$1" || return 1
}
stock && physical_check && dirty_valid || { echo STOP_PREFLIGHT_STOCK_OR_MAP; exit 1; }
echo PRECHECK_OK; cat /proc/uptime
/bin/busybox sleep 30 || exit 1
stock && physical_check && dirty_valid || { echo STOP_CHANGED; exit 1; }
: > "$T.samples"
sample BASELINE || exit 1
armed=1
trap 'if [ "$armed" = 1 ]; then restore || echo RESTORE_UNCONFIRMED; fi' 0
trap 'exit 1' INT TERM
prev=NONE; applied=NONE; n=0
while [ "$n" -lt 60 ]; do
    changed=0
    now=$(panel) || { echo STOP_PANEL_UNKNOWN; exit 1; }
    if [ "$now" = "$prev" ] && [ "$now" != "$applied" ]; then
        apply "$now"; rc=$?
        case "$rc" in 0) applied=$now; changed=1;; 2) ;; *) echo STOP_APPLY; exit 1;; esac
    fi
    prev=$now
    n=$((n+1))
    /bin/busybox sleep 2 || exit 1
    if [ "$changed" = 1 ] && [ "$(panel)" = "$applied" ]; then
        check && sample "${applied}_AFTER_2S" || exit 1
    fi
done
restore || exit 1
armed=0
sample FINAL_LOCAL || exit 1
/bin/busybox sleep 20
if check; then sample FINAL_REFRESH; fi
if stock; then echo STOCK_PAIR_OK; else echo STOCK_PAIR_NOT_CONFIRMED; fi
echo U15_END
