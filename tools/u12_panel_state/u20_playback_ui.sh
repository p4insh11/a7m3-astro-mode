#!/bin/sh
# ILCE-7M3 4.03; U13 same boot only. U20: heap growth-compatible identity guards; verify playback and restore.
# Experimental local filter plus native dirty bit; never write effective cache or global flag.
trap '' HUP
P=/proc/163/mem
T=/tmp_network/u20
read32() {
    /bin/busybox dd if="$P" of="$T.cur" bs=4 skip="$1" count="$2" 2>/dev/null
}
is() { /bin/busybox cmp -s "$T.cur" "$1"; }
fail() { echo "GUARD_FAIL $1"; return 1; }
proc_epoch() {
    set -- $(cat /proc/163/stat 2>/dev/null)
    [ "$#" -ge 22 ] && [ "$1" = 163 ] && [ "$2" = '(im.elf)' ] || return 1
    shift 21
    case "$1" in ''|*[!0-9]*) return 1;; esac
    echo "$1"
}
# Validate the named heap actually covers every previously verified object field.
# Its upper end may grow during playback; no assumption about exact heap size.
heap_ok() {
    while read -r range perm offset dev inode name; do
        [ "$name" = '[heap]' ] || continue
        [ "$perm" = rw-p ] && [ "$offset" = 00000000 ] &&
        [ "$dev" = 00:00 ] && [ "$inode" = 0 ] &&
        [ "${range%-*}" = 00016000 ] || return 1
        lo=$((0x${range%-*})); hi=$((0x${range#*-}))
        [ "$lo" -le $((0xed8c4)) ] && [ "$hi" -ge $((0xed938)) ]
        return $?
    done < /proc/163/maps
    return 1
}
identity() {
    [ -n "$epoch" ] && [ "$(proc_epoch)" = "$epoch" ] || { fail PROCESS_EPOCH; return 1; }
    /bin/busybox grep -q '^065d8000-077cd000 r-xp 00000000 .* /usr/lib/libObj.so$' /proc/163/maps &&
    /bin/busybox grep -q '^077d5000-078c8000 rw-p 011f5000 .* /usr/lib/libObj.so$' /proc/163/maps &&
    /bin/busybox grep -q '^078c8000-07907000 rw-p 00000000' /proc/163/maps || { fail LIBOBJ_MAP; return 1; }
    heap_ok || { fail HEAP_COVERAGE; return 1; }
    read32 31665316 1 && is "$T.singleton" || { fail SINGLETON; return 1; }
    read32 243249 1 && is "$T.link" || { fail GRAPHICS_LINK; return 1; }
    read32 243252 3 && is "$T.header" || { fail SCREEN_HEADER; return 1; }
    read32 243260 1 && is "$T.node" || { fail NODE_VPTR; return 1; }
}
check() {
    [ -s /tmp_network/u13.sig ] &&
    /bin/busybox grep -q '^U13_END$' /tmp_network/u13.log || { fail U13; return 1; }
    identity
}
epoch=$(proc_epoch) || { echo STOP_PROCESS_EPOCH; exit 1; }
echo "PROCESS_EPOCH $epoch"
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
    identity && dirty_valid || { echo STOP_DIRTY_VALUE; return 1; }
    if is "$T.flag2"; then
        # Re-read exact expected word before changing only bit0. Native owns clearing it.
        read32 243262 1 && is "$T.flag2" || { echo DIRTY_MOVED; return 1; }
        write_word "$T.flag3" "$P" 243262 || return 1
    fi
    dirty_valid || { echo STOP_DIRTY_READBACK; return 1; }
    echo DIRTY_REQUESTED
}
restore() {
    identity && read32 243275 1 || { echo RESTORE_STOP_ID; return 1; }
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
# Use fractional sleep only if supported and uptime advances; otherwise fall back.
uptime_cs() {
    read -r stamp rest < /proc/uptime || return 1
    sec=${stamp%%.*}; frac=${stamp#*.}; frac=${frac#0}
    [ -n "$frac" ] || frac=0
    echo $((sec * 100 + frac))
}
before=$(uptime_cs) || exit 1
interval=1
if /bin/busybox sleep 0.25 2>/dev/null; then
    after=$(uptime_cs) || exit 1
    if [ "$((after-before))" -ge 15 ]; then interval=0.25; fi
fi
echo "POLL_INTERVAL $interval"
echo PRECHECK_OK; cat /proc/uptime
/bin/busybox sleep 30 || exit 1
stock && physical_check && dirty_valid || { echo STOP_CHANGED; exit 1; }
: > "$T.samples"
sample BASELINE || exit 1
armed=1
trap 'if [ "$armed" = 1 ]; then restore || echo RESTORE_UNCONFIRMED; fi' 0
trap 'exit 1' INT TERM
prev=NONE; applied=NONE; followup=NONE
read -r started rest < /proc/uptime
deadline=$(( ${started%%.*} + 90 ))
echo ACTIVE_START; cat /proc/uptime
while :; do
    read -r tick rest < /proc/uptime || exit 1
    [ "${tick%%.*}" -lt "$deadline" ] || break
    now=$(panel) || { echo STOP_PANEL_UNKNOWN; exit 1; }
    if [ "$followup" != NONE ]; then
        if [ "$now" = "$followup" ]; then
            check && sample "${followup}_FOLLOWUP" || exit 1
        fi
        followup=NONE
    fi
    if [ "$now" != "$prev" ]; then
        echo "PANEL_OBSERVED $now"; cat /proc/uptime
    fi
    if [ "$now" = "$prev" ] && [ "$now" != "$applied" ]; then
        apply "$now"; rc=$?
        case "$rc" in 0) applied=$now; followup=$now;; 2) ;; *) echo STOP_APPLY; exit 1;; esac
    fi
    prev=$now
    /bin/busybox sleep "$interval" || exit 1
done
echo ACTIVE_END; cat /proc/uptime
restore || exit 1
armed=0
sample FINAL_LOCAL || exit 1
/bin/busybox sleep 10
if check; then sample FINAL_REFRESH; fi
if stock; then echo STOCK_PAIR_OK; else echo STOCK_PAIR_NOT_CONFIRMED; exit 1; fi
echo U20_END
