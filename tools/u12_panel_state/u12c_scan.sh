#!/bin/sh
# U12c — ILCE-7M3 4.03, search remaining named heap for ObjDisplay signature.
# No modules, no process writes, no GPU or device access. One bounded ordinary heap slice.
B=/bin/busybox
P=/proc/163
T=/tmp_network/u12c
umask 077
trap '' HUP
page=${1:-181}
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
echo U12C_START; cat /proc/uptime; echo "$line"
printf '\174\112\010\041\055\351\370\117\172\104\052\043\000\257\172\114\005\106\103\364\344\312\171\113\174\104\005\365\310\173\130\106\343\130\010\063\053\140\000\043' > "$T.expected"
$B dd if="$P/mem" of="$T.cur" bs=4 skip=30043243 count=10 2>/dev/null && $B cmp -s "$T.cur" "$T.expected" || { echo STOP_CTOR; exit 1; }
printf '\051\136\051\007\331\146\051\007\351\134\051\007\305\133\051\007\241\132\051\007' > "$T.expected"
$B dd if="$P/mem" of="$T.cur" bs=4 skip=31518550 count=5 2>/dev/null && $B cmp -s "$T.cur" "$T.expected" || { echo STOP_VTABLE; exit 1; }
echo SIGNATURES_OK
# Verify fixed-string binary search even after NUL bytes before reading more RAM.
export LC_ALL=C
pattern=$(printf '\130\275\203\007')
printf '\000\000X\130\275\203\007Y\000' > "$T.test"
if ! $B grep -aFq "$pattern" "$T.test" || $B grep -aFq "NEVER_MATCH_123" "$T.test"; then
    echo STOP_BINARY_GREP; exit 1
fi
printf 'X\130\275\203\007Y\000' > "$T.test"
$B grep -aFq "$pattern" "$T.test" || { echo STOP_BINARY_GREP; exit 1; }
# One page overlap catches structures spanning slice boundaries. Default resumes
# at 0xb5000, one page before the end of U12a. Optional decimal resume page.
case "$page" in ''|*[!0-9]*) echo STOP_PAGE; exit 1;; esac
[ "$page" -ge 22 ] && [ "$page" -lt 1536 ] || { echo STOP_PAGE; exit 1; }
endpage=$((0x$end/4096))
echo BINARY_GREP_OK
while [ "$page" -lt "$endpage" ]; do
    check || { echo STOP_MAP_CHANGED; exit 1; }
    [ "$( $B grep '\[heap\]' "$P/maps" )" = "$line" ] || { echo STOP_HEAP_CHANGED; exit 1; }
    count=$((endpage-page)); [ "$count" -le 17 ] || count=17
    $B dd if="$P/mem" of="$T.raw" bs=4096 skip="$page" count="$count" 2>/dev/null || { echo STOP_READ; exit 1; }
    check && [ "$( $B grep '\[heap\]' "$P/maps" )" = "$line" ] || { echo STOP_MAP_CHANGED_AFTER; exit 1; }
    $B grep -aFq "$pattern" "$T.raw"
    rc=$?
    if [ "$rc" -eq 0 ]; then
        printf 'HIT base=0x%08x pages=%s next_page=%s\n' "$((page*4096))" "$count" "$((page+16))"
        ls -l "$T.raw"; echo U12C_HIT; exit 0
    fi
    [ "$rc" -eq 1 ] || { echo STOP_GREP_READ; exit 1; }
    [ "$count" -gt 16 ] || break
    page=$((page+16))
done
echo U12C_NO_HIT
