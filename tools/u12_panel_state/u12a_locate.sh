#!/bin/sh
# U12a — ILCE-7M3 4.03, read-only cold-start ObjDisplay candidate capture.
# No modules, no process writes, no GPU or device access. One bounded ordinary heap slice.
B=/bin/busybox
P=/proc/163
T=/tmp_network/u12a
umask 077
trap '' HUP
check() {
    [ "$(cat "$P/comm" 2>/dev/null)" = im.elf ] &&
    $B grep -q '^065d8000-077cd000 r-xp 00000000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -q '^077d5000-078c8000 rw-p 011f5000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -Eq '^00016000-00[12345][0-9a-f]{2}000 rw-p.*\[heap\]' "$P/maps"
}
check || { echo STOP_MAP_CHANGED; exit 1; }
# Require actual heap end >= 0xb6000, without assuming old process allocations.
line=$($B grep '\[heap\]' "$P/maps")
set -- $line
end=${1#*-}
[ "$((0x$end))" -ge "$((0xb6000))" ] || { echo STOP_HEAP_SHORT; exit 1; }
echo U12A_START; cat /proc/uptime; echo "$line"
printf '\174\112\010\041\055\351\370\117\172\104\052\043\000\257\172\114\005\106\103\364\344\312\171\113\174\104\005\365\310\173\130\106\343\130\010\063\053\140\000\043' > "$T.expected"
$B dd if="$P/mem" of="$T.cur" bs=4 skip=30043243 count=10 2>/dev/null && $B cmp -s "$T.cur" "$T.expected" || { echo STOP_CTOR; exit 1; }
printf '\051\136\051\007\331\146\051\007\351\134\051\007\305\133\051\007\241\132\051\007' > "$T.expected"
$B dd if="$P/mem" of="$T.cur" bs=4 skip=31518550 count=5 2>/dev/null && $B cmp -s "$T.cur" "$T.expected" || { echo STOP_VTABLE; exit 1; }
echo SIGNATURES_OK
# 160 pages / 640 KiB, direct known ordinary heap only. Never follow unknown pointers.
$B dd if="$P/mem" of="$T.raw" bs=4096 skip=22 count=160 || { echo STOP_READ; exit 1; }
check || { echo STOP_MAP_CHANGED_AFTER; exit 1; }
line2=$($B grep '\[heap\]' "$P/maps")
[ "$line" = "$line2" ] || { echo STOP_HEAP_CHANGED; exit 1; }
ls -l "$T.raw"; cat /proc/uptime; echo U12A_END
