#!/bin/sh
# E4 read-only registry evidence. No camera memory writes or MMIO.
B=/bin/busybox
P=/proc/163
T=/tmp_network/e4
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
    $B grep -q '^15b18000-.* rw-p 00000000 00:00 0 *$' "$P/maps" &&
    $B grep -q '^065d8000-077cd000 r-xp 00000000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -q '^077d5000-078c8000 rw-p 011f5000 .* /usr/lib/libObj.so$' "$P/maps" &&
    $B grep -q '^078c8000-.* rw-p 00000000 00:00 0 *$' "$P/maps"
}
mapped() {
    local a=$1 n=$2 kind=$3 range perm off dev inode path lo hi
    [ "$a" -ge 90112 ] && [ "$n" -ge 4 ] && [ "$n" -le 128 ] &&
    [ "$a" -lt 805306368 ] && [ "$((a+n))" -le 805306368 ] || return 1
    while read -r range perm off dev inode path; do
        lo=$((0x${range%-*})); hi=$((0x${range#*-}))
        [ "$a" -ge "$lo" ] && [ "$((a+n))" -le "$hi" ] || continue
        case "$kind:$perm:$path" in
            vu:r-xp:/usr/lib/viewUnified2.so|vu:rw-p:/usr/lib/viewUnified2.so|obj:r-xp:/usr/lib/libObj.so|obj:rw-p:/usr/lib/libObj.so) return 0;;
            data:rw-p:'[heap]'|data:rw-p:) [ "$dev" = 00:00 ] && [ "$inode" = 0 ] && return 0;;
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
# BusyBox has no od/hexdump on this build. Compare against a zero word.
decode() {
    local rc result pos oct zero val=0 seen=0
    result=$($B cmp -l "$1" "$T.zero" 2>/dev/null); rc=$?
    [ "$rc" -le 1 ] || return 1
    set -- $result
    while [ "$#" -gt 0 ]; do
        [ "$#" -ge 3 ] || return 1
        pos=$1; oct=$2; zero=$3; shift 3
        case "$pos" in 1|2|3|4) ;; *) return 1;; esac
        case "$oct" in ''|*[!0-7]*) return 1;; esac
        case "$zero" in 0|00|000) ;; *) return 1;; esac
        [ "${#oct}" -le 3 ] && [ "$((0$oct))" -le 255 ] &&
        [ "$((seen & (1 << (pos-1))))" -eq 0 ] || return 1
        seen=$((seen | (1 << (pos-1))))
        val=$((val | (0$oct << ((pos-1)*8))))
    done
    [ "$rc" -eq 0 ] || [ "$seen" -ne 0 ] || return 1
    # ARM 32-bit shell arithmetic may represent high-bit IDs as negative.
    echo "$val"
}
word() {
    readpart "$1" 4 "$2" "$T.word" && decode "$T.word"
}
capture() {
    readpart "$1" "$2" "$3" "$T.cur" || return 1
    cat "$T.cur" >> "$T.raw" || stop APPEND
    printf 'REGION %s addr=0x%08x bytes=%s\n' "$4" "$1" "$2"
}
sig() {
    printf "$3" > "$T.sig"
    readpart "$1" 16 "$2" "$T.cur" && $B cmp -s "$T.cur" "$T.sig"
}
precheck() {
    start=$(epoch)
    [ -n "$start" ] && maps_ok || stop MAP
    sig "$((0x65d8000+0x5bbe78))" obj '\003\113\004\112\173\104\200\265\000\257\233\130\030\150\200\275' &&
    sig "$((0x65d8000+0x5b8854))" obj '\055\351\360\103\203\260\002\257\014\106\220\106\231\106\076\152' &&
    sig "$((0x150b6000+0x3ddbc0))" vu '\006\113\001\106\006\112\173\104\200\265\000\257\233\130\030\150' || stop SIGNATURE
    printf '\000\000\000\000' > "$T.zero"
    printf '\001\000\003\177' > "$T.self"
    decoder=0
    if [ "$(decode "$T.zero")" = 0 ] && [ "$(decode "$T.self")" = "$((0x7f030001))" ]; then decoder=1; fi
    echo "PRECHECK_OK epoch=$start decoder=$decoder"
}
# A lookup follows only verified, bounded nodes in ordinary process RAM.
# Stop at group header/vtable evidence; no speculative third-level pointers.
lookup() {
    local base=$1 key=$2 label=$3 p k next i=0 last=0 v
    p=$(word "$((base+4*(key & 15)))" data) || return 1
    while [ "$p" != 0 ] && [ "$i" -lt 8 ]; do
        [ "$(uptime_sec)" -lt "$deadline" ] || return 1
        [ "$p" != "$last" ] && mapped "$p" 16 data || return 1
        k=$(word "$((p+8))" data) || return 1
        [ "$((k & 15))" -eq "$((key & 15))" ] || return 1
        next=$(word "$((p+12))" data) || return 1
        if [ "$k" = "$key" ]; then
            capture "$p" 16 data "$label" >&2 || return 1
            [ "$(word "$((p+8))" data)" = "$key" ] || return 1
            echo "$p"; return 0
        fi
        last=$p; p=$next; i=$((i+1))
    done
    return 1
}
snapshot() {
    local state=$1 vp rp lay key n group vt slot got1 got2 vtgroup
    echo "STATE $state"; cat /proc/uptime
    capture "$((0x150b6000+0x8ede54))" 4 vu view_got || stop ANCHOR
    # Explicit GOT addresses, plus their statically decoded BSS targets.
    capture "$((0x65d8000+0x12740f4))" 4 obj registry_got || stop ANCHOR
    capture "$((0x15b3d33c))" 4 data view_ptr || stop ANCHOR
    capture "$((0x078cb16c))" 4 data registry_ptr || stop ANCHOR
    [ "$decoder" = 1 ] || { echo DECODER_UNAVAILABLE_FIXED_ONLY; return; }
    got1=$(word "$((0x150b6000+0x8ede54))" vu) || return
    got2=$(word "$((0x65d8000+0x12740f4))" obj) || return
    [ "$got1" = "$((0x15b3d33c))" ] && [ "$got2" = "$((0x078cb16c))" ] || { echo GOT_MISMATCH; return; }
    vp=$(word "$got1" data) || return
    rp=$(word "$got2" data) || return
    [ "$rp" = 0 ] || capture "$rp" 64 data registry_buckets || echo REGISTRY_RANGE
    [ "$vp" != 0 ] || { echo VIEW_NULL; return; }
    vt=$(word "$vp" data) || { echo VIEW_RANGE; return; }
    printf 'VIEW addr=0x%08x vptr=0x%08x\n' "$vp" "$vt"
    [ "$vt" = "$((0x150b6000+0x87b600))" ] || { echo VIEW_NOT_SETTING_MENU; return; }
    [ "$(word "$((vp+0x28))" data)" = "$((0x150b6000+0x87b778))" ] || { echo VIEW_SECONDARY_MISMATCH; return; }
    capture "$((vp+0x74))" 36 data view_ids || return
    [ "$state" = MENU ] || return 0
    lay=$(word "$((vp+0x74))" data) || return
    [ "$rp" != 0 ] || return
    n=$(lookup "$rp" "$lay" layouter) || { echo LAYOUT_NOT_FOUND; return; }
    capture "$((n+0x14))" 64 data group_buckets || return
    for slot in 128 132 136 140 144 148; do
        [ "$(uptime_sec)" -lt "$deadline" ] || { echo LOOKUP_TIME_LIMIT; return 0; }
        [ "$(word "$got1" data)" = "$vp" ] && [ "$(word "$vp" data)" = "$vt" ] || { echo VIEW_CHANGED; return; }
        key=$(word "$((vp+slot))" data) || return
        [ "$key" != "$((0x35cc4d2e))" ] || continue
        group=$(lookup "$((n+0x14))" "$key" group) || { echo GROUP_NOT_FOUND; continue; }
        vtgroup=$(word "$group" data) || continue
        if mapped "$((vtgroup+0x38))" 4 obj; then
            capture "$((vtgroup+0x38))" 4 obj group_getter || return
        elif mapped "$((vtgroup+0x38))" 4 vu; then
            capture "$((vtgroup+0x38))" 4 vu group_getter || return
        else
            echo GROUP_VTABLE_RANGE
        fi
    done
    echo VIEW_REGISTRY_CAPTURED
}
uptime_sec() { read -r t rest < /proc/uptime; echo "${t%.*}"; }
wait_until() {
    local delta=$((begin+$1-$(uptime_sec)))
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
snapshot SERVICE
echo WAIT_MENU
wait_until 30
deadline=$((begin+65))
snapshot MENU
echo WAIT_POPUP
wait_until 80
snapshot POPUP
echo E4_END
ls -l "$T.raw"
