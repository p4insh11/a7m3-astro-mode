#!/bin/sh
# U12b — same boot as U12a, unique candidate address only, read-only object snapshots.
B=/bin/busybox
P=/proc/163
T=/tmp_network/u12b
umask 077
trap '' HUP
case "${1:-}" in 0x[0-9a-fA-F]*) ;; *) echo STOP_ADDRESS; exit 1;; esac
# Reject anything except one literal hexadecimal value before arithmetic.
printf '%s\n' "$1" | $B grep -Eq '^0x[0-9a-fA-F]{1,8}$' || { echo STOP_ADDRESS; exit 1; }
A=$(($1))
[ "$A" -ge "$((0x16000))" ] && [ "$((A+0x2c8))" -le "$((0xb6000))" ] && [ "$((A%4))" -eq 0 ] || { echo STOP_BOUNDS; exit 1; }
check() {
    [ -s /tmp_network/u12a.raw ] && [ "$(cat "$P/comm" 2>/dev/null)" = im.elf ] &&
    $B grep -q '^065d8000-077cd000 r-xp 00000000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -q '^077d5000-078c8000 rw-p 011f5000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -Eq '^00016000-00[12345][0-9a-f]{2}000 rw-p.*\[heap\]' "$P/maps" || return 1
    line=$($B grep '\[heap\]' "$P/maps")
    set -- $line; end=${1#*-}
    [ "$((0x$end))" -ge "$((A+0x2c8))" ] || return 1
    for n in 0 624 672; do
        case "$n" in
            0) printf '\130\275\203\007' > "$T.expected";;
            624) printf '\230\276\203\007' > "$T.expected";;
            672) printf '\260\303\203\007' > "$T.expected";;
        esac
        $B dd if="$P/mem" of="$T.cur" bs=4 skip="$(((A+n)/4))" count=1 2>/dev/null && $B cmp -s "$T.cur" "$T.expected" || return 1
    done
}
sample() {
    check || { echo "STOP_ID $1"; return 1; }
    echo "SAMPLE $1"; cat /proc/uptime
    $B dd if="$P/mem" of="$T.one" bs=4 skip="$((A/4))" count=178 2>/dev/null || return 1
    check || { echo "STOP_ID_AFTER $1"; return 1; }
    cat "$T.one" >> "$T.raw"
}
echo U12B_START "$1"
: > "$T.raw"
sample SERVICE || exit 1
$B sleep 35; sample LCD1 || exit 1
$B sleep 25; sample EVF1 || exit 1
$B sleep 25; sample LCD2 || exit 1
$B sleep 25; sample EVF2 || exit 1
$B sleep 25; sample LCD3 || exit 1
ls -l "$T.raw"; echo U12B_END
