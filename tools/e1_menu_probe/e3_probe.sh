#!/bin/sh
# E3: read-only 4.03 menu widget discovery. No MMIO, no process writes, no modules.
# Only named ordinary heap and fixed, verified viewUnified2 mappings.
B=/bin/busybox
P=/proc/163
T=/tmp_network/e3
umask 077
export LC_ALL=C
trap '' HUP
stop() { echo "STOP_$1"; exit 1; }
size_is() { set -- $(ls -l "$1"); [ "$5" = "$expected_size" ]; }
epoch() {
    # stat's comm is known from comm check; field 22 = process start time.
    set -- $(cat "$P/stat" 2>/dev/null)
    [ "$#" -ge 22 ] && [ "$2" = "(im.elf)" ] && printf '%s\n' "${22}"
}
maps_ok() {
    [ "$(cat "$P/comm" 2>/dev/null)" = im.elf ] &&
    [ "$(epoch)" = "$start" ] &&
    $B grep -q '^150b6000-15900000 r-xp 00000000 .* /usr/lib/viewUnified2.so$' "$P/maps" &&
    $B grep -q '^15907000-15b18000 rw-p 00849000 .* /usr/lib/viewUnified2.so$' "$P/maps" &&
    $B grep -q '^15b18000-.* rw-p 00000000 00:00 0 *$' "$P/maps"
}
# Fixed addresses, exact mapped region check for every read.
mapped() {
    local a=$1 n=$2 kind=$3 range perm off dev inode path lo hi
    while read -r range perm off dev inode path; do
        lo=$((0x${range%-*})); hi=$((0x${range#*-}))
        [ "$a" -ge "$lo" ] && [ "$((a+n))" -le "$hi" ] || continue
        case "$kind:$perm:$path" in
            heap:rw-p:'[heap]') [ "$lo" -eq "$((0x16000))" ] && return 0;;
            vu:r-xp:/usr/lib/viewUnified2.so|vu:rw-p:/usr/lib/viewUnified2.so) return 0;;
            bss:rw-p:) [ "$lo" -eq "$((0x15b18000))" ] && [ "$dev" = 00:00 ] && [ "$inode" = 0 ] && return 0;;
        esac
        return 1
    done < "$P/maps"
    return 1
}
readpart() {
    local a=$1 n=$2 kind=$3 out=$4 expected_size=$2
    [ "$((a%4))" -eq 0 ] && [ "$((n%4))" -eq 0 ] &&
    maps_ok && mapped "$a" "$n" "$kind" &&
    $B dd if="$P/mem" of="$out" bs=4 skip="$((a/4))" count="$((n/4))" 2>/dev/null &&
    size_is "$out" && maps_ok && mapped "$a" "$n" "$kind"
}
sig() {
    readpart "$1" 16 vu "$T.cur" && $B cmp -s "$T.cur" "$2"
}
precheck() {
    start=$(epoch)
    [ -n "$start" ] || stop EPOCH
    maps_ok || stop MAP
    printf '\000\365\300\063\003\365\324\163\260\265\004\106\032\170\000\257' > "$T.layout"
    printf '\370\265\000\257\020\114\021\113\174\104\346\130\063\150\023\360' > "$T.mgr"
    sig "$((0x150b6000+0x58308c))" "$T.layout" &&
    sig "$((0x150b6000+0x161950))" "$T.mgr" || stop SIGNATURE
    pattern=$(printf '\230\264\230\025')
    printf '%s' "$pattern" > "$T.vptr"
    # Check binary search (including leading NUL) before any heap scan.
    printf '\000X%sY\000' "$pattern" > "$T.selftest"
    $B grep -aFq "$pattern" "$T.selftest" || stop BINARY_GREP
    if $B grep -aFq NEVER_MATCH_123 "$T.selftest"; then stop BINARY_GREP; fi
    readpart "$((0x150b6000+0x8d5644))" 4 vu "$T.cur" || stop VT_READ
    printf '\215\220\143\025' > "$T.slot"
    $B cmp -s "$T.cur" "$T.slot" || stop VT_SLOT
    echo "PRECHECK_OK epoch=$start"
}
append() {
    # Log offset is implicit in ordered region records. No process pointer traversal.
    readpart "$1" "$2" "$3" "$T.cur" || stop REGION
    cat "$T.cur" >> "$T.raw" || stop APPEND
    printf 'REGION %s addr=0x%08x bytes=%s\n' "$4" "$1" "$2"
}
root_snapshot() {
    echo "STATE $1"; cat /proc/uptime
    append "$((0x150b6000+0xa673dc))" 40 bss root
    append "$((0x150b6000+0x8e4d88))" 4 vu popup_slot
}
sample_widget() {
    local a=$1 i
    readpart "$a" 4 heap "$T.cur" || { echo CANDIDATE_RANGE_LOST; return 1; }
    $B cmp -s "$T.cur" "$T.vptr" || { echo CANDIDATE_VPTR_LOST; return 1; }
    mapped "$a" "$((0x181b0))" heap || { echo CANDIDATE_OBJECT_SHORT; return 1; }
    printf 'CANDIDATE 0x%08x\n' "$a"
    append "$a" 4 heap vptr
    append "$((a+0x1b8))" 44 heap counts
    for i in 0 1 2 3 4 5 6; do
        append "$((a+0xb80+i*0x220))" 4 heap "icon_$i"
        append "$((a+0x1a60+i*0x220))" 4 heap "bar_$i"
    done
    append "$((a+0x18194))" 28 heap tail
}
find_aligned() {
    local off=$1 n=$2 a rc
    # All splits are at four-byte boundaries, so aligned matches never split.
    $B dd if="$T.chunk" of="$T.part" bs=4 skip="$off" count="$n" 2>/dev/null || stop SPLIT
    $B grep -aFq "$pattern" "$T.part"; rc=$?
    [ "$rc" -eq 0 ] || { [ "$rc" -eq 1 ] && return 0; stop GREP; }
    if [ "$n" -eq 1 ]; then
        $B cmp -s "$T.part" "$T.vptr" || return 0
        hits=$((hits+1)); [ "$hits" -le 8 ] || stop TOO_MANY_HITS
        a=$((page*4096+off*4))
        if sample_widget "$a"; then echo "$a" >> "$T.candidates"; fi
        return 0
    fi
    find_aligned "$off" "$((n/2))"
    find_aligned "$((off+n/2))" "$((n-n/2))"
}
scan() {
    local line end endpage page pages hits=0 rc expected_size
    line=$($B grep '\[heap\]$' "$P/maps") || stop HEAP
    set -- $line
    [ "${1%-*}" = 00016000 ] && [ "$2" = rw-p ] || stop HEAP_MAP
    end=$((0x${1#*-}))
    [ "$end" -gt "$((0x16000))" ] && [ "$end" -le "$((0x816000))" ] || stop HEAP_LIMIT
    endpage=$((end/4096)); page=22
    : > "$T.candidates"
    echo "SCAN_START $line"
    while [ "$page" -lt "$endpage" ]; do
        maps_ok && [ "$($B grep '\[heap\]$' "$P/maps")" = "$line" ] || stop HEAP_CHANGED
        pages=$((endpage-page)); [ "$pages" -le 32 ] || pages=32
        expected_size=$((pages*4096))
        $B dd if="$P/mem" of="$T.chunk" bs=4096 skip="$page" count="$pages" 2>/dev/null &&
        size_is "$T.chunk" && maps_ok &&
        [ "$($B grep '\[heap\]$' "$P/maps")" = "$line" ] || stop HEAP_READ
        $B grep -aFq "$pattern" "$T.chunk"; rc=$?
        case "$rc" in 0) find_aligned 0 "$((pages*1024))";; 1) :;; *) stop GREP;; esac
        page=$((page+pages))
    done
    echo "SCAN_END hits=$hits"
}
uptime_sec() {
    read -r t rest < /proc/uptime
    echo "${t%.*}"
}
wait_until() {
    local now delta
    now=$(uptime_sec)
    delta=$((begin+$1-now))
    [ "$delta" -gt 0 ] || stop SCHEDULE_OVERRUN
    $B sleep "$delta"
}
case "$1" in
    CHECK) precheck; exit 0;;
    BATCH) ;;
    *) stop MODE;;
esac
precheck
: > "$T.raw"
begin=$(uptime_sec)
root_snapshot SERVICE
echo WAIT_MENU_A; wait_until 30
root_snapshot MENU_A
scan
echo MENU_A_DONE; cat /proc/uptime
wait_until 70
root_snapshot MENU_B
while read -r a; do sample_widget "$a" || echo CANDIDATE_CHANGED; done < "$T.candidates"
echo MENU_B_DONE; cat /proc/uptime
wait_until 105
root_snapshot POPUP
while read -r a; do sample_widget "$a" || echo CANDIDATE_CHANGED; done < "$T.candidates"
sig "$((0x150b6000+0x58308c))" "$T.layout" || stop FINAL_SIGNATURE
echo E3_END; cat /proc/uptime
ls -l "$T.raw"
