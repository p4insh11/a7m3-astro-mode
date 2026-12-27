#!/bin/sh
# E5 targeted native menu widget lookup. No camera memory writes or MMIO.
B=/bin/busybox
P=/proc/163
T=/tmp_network/e5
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
object_range() {
    local a=$1 n=$2 range perm off dev inode path lo hi
    [ "$a" -ge 90112 ] && [ "$((a+n))" -le 805306368 ] || return 1
    while read -r range perm off dev inode path; do
        lo=$((0x${range%-*})); hi=$((0x${range#*-}))
        [ "$a" -ge "$lo" ] && [ "$((a+n))" -le "$hi" ] || continue
        case "$perm:$path" in
            rw-p:'[heap]'|rw-p:) [ "$dev" = 00:00 ] && [ "$inode" = 0 ] && return 0;;
        esac
        return 1
    done < "$P/maps"
    return 1
}
readpart() {
    local a=$1 n=$2 kind=$3 out=$4 expected_size=$2
    { [ -z "$deadline" ] || [ "$(uptime_sec)" -lt "$deadline" ]; } &&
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
    printf '\307\242\334\252' > "$T.high"
    [ "$decoder" = 1 ] && [ "$(decode "$T.high")" = "$((0xaadca2c7))" ] || { echo STOP_DECODER; exit 1; }
    sig "$((0x150b6000+0x21d060))" vu '\004\106\074\367\340\354\234\113\050\106\305\370\104\102\216\111' &&
    sig "$((0x65d8000+0x5b7408))" obj '\055\351\360\103\205\260\117\360\000\010\002\257\006\106\220\370' &&
    sig "$((0x65d8000+0x5b6f40))" obj '\055\351\360\101\004\106\000\257\010\106\016\106\002\360\336\371' &&
    sig "$((0x65d8000+0x5b7908))" obj '\320\370\250\001\200\265\000\257\003\150\233\153\230\107\200\275' || stop LOOKUP_SIGNATURE
    [ "$(word "$((0x150b6000+0x21d2a8))" vu)" = "$((0xaadca2c7))" ] || stop LAYOUT_ID
    [ "$(word "$((0x150b6000+0x20f3dc))" vu)" = "$((0xa056f604))" ] &&
    [ "$(word "$((0x150b6000+0x20f574))" vu)" = "$((0xa056f604))" ] &&
    [ "$(word "$((0x150b6000+0x20f3e4))" vu)" = "$((0x984516c0))" ] &&
    [ "$(word "$((0x150b6000+0x20f580))" vu)" = "$((0x984516c0))" ] || stop WIDGET_ID
    [ "$(word "$((0x150b6000+0x30a66c))" vu)" = "$((0xa056f604))" ] &&
    [ "$(word "$((0x150b6000+0x30a678))" vu)" = "$((0x984516c0))" ] || stop ALT_WIDGET_ID
    [ "$(word "$((0x150b6000+0x20f3b0))" vu)" = "$((0xdfdc8ddd))" ] &&
    [ "$(word "$((0x150b6000+0x20f4f8))" vu)" = "$((0xc4b7be6c))" ] &&
    [ "$(word "$((0x150b6000+0x30a11c))" vu)" = "$((0x5c239777))" ] &&
    [ "$(word "$((0x150b6000+0x30a638))" vu)" = "$((0xfd4809cb))" ] || stop GROUP_ID
    [ "$(word "$((0x65d8000+0x12740f4))" obj)" = "$((0x078cb16c))" ] || stop GOT
    echo "PRECHECK_OK epoch=$start decoder=$decoder"
}
# A lookup follows only verified, bounded nodes in ordinary process RAM.
# Follow only exact ID matches through statically identified hash tables.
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
uptime_sec() { read -r t rest < /proc/uptime; echo "${t%.*}"; }
wait_until() {
    local delta=$((begin+$1-$(uptime_sec)))
    [ "$delta" -gt 0 ] || stop SCHEDULE_OVERRUN
    $B sleep "$delta"
}
# All ids are obtained from firmware converter methods, not E4 pointer guesses.
group_probe() {
    local gkey=$1 cv=$2 node=$3 p v l c ct w wn i
    printf 'GROUP_KEY 0x%08x\n' "$gkey"
    p=$(lookup "$((node+0x14))" "$gkey" group) || { echo GROUP_ABSENT; return 0; }
    v=$(word "$p" data) || return 0
    printf 'GROUP_VPTR 0x%08x\n' "$v"
    if [ "$v" = "$((0x65d8000+0x1247fa0))" ]; then
        [ "$(word "$((v+0x38))" obj)" = "$((0x65d8000+0x5b7909))" ] || { echo PROXY_SLOT_UNKNOWN; return 0; }
        capture "$((p+0x1a8))" 16 data proxy_fields || return 0
        l=$(word "$((p+0x1a8))" data) || return 0
    elif [ "$v" = "$((0x65d8000+0x1247ef8))" ]; then
        l=$p
    else
        echo GROUP_TYPE_UNKNOWN; return 0
    fi
    [ "$l" != 0 ] || { echo LAYOUT_NULL; return 0; }
    v=$(word "$l" data) || return 0
    printf 'LAYOUT addr=0x%08x vptr=0x%08x\n' "$l" "$v"
    [ "$v" = "$((0x65d8000+0x1247ef8))" ] &&
    [ "$(word "$((v+0x38))" obj)" = "$((0x65d8000+0x5b7409))" ] || { echo LAYOUT_TYPE_UNKNOWN; return 0; }
    capture "$l" 32 data layout_header || return 0
    # Native getter first obtains the converter's master ID. Its statically
    # confirmed result for the target is the no-master sentinel (direct lookup).
    c=$(word "$((l+0x18))" data) || return 0
    [ "$c" != 0 ] || return 0
    ct=$(word "$c" data) || return 0
    printf 'CONVERTER addr=0x%08x vptr=0x%08x\n' "$c" "$ct"
    [ "$ct" = "$cv" ] || { echo CONVERTER_TYPE_UNKNOWN; return 0; }
    capture "$((ct+0x8c))" 4 vu converter_getter || return 0
    case "$cv" in
        "$((0x150b6000+0x87af98))") [ "$(word "$((ct+0x8c))" vu)" = "$((0x150b6000+0x20f3c1))" ] || return 0;;
        "$((0x150b6000+0x87b1a8))") [ "$(word "$((ct+0x8c))" vu)" = "$((0x150b6000+0x20f509))" ] || return 0;;
        "$((0x150b6000+0x88d440))") [ "$(word "$((ct+0x8c))" vu)" = "$((0x150b6000+0x30a649))" ] || return 0;;
        *) return 0;;
    esac
    capture "$((l+0x1c))" 64 data widget_buckets || return 0
    wn=$(lookup "$((l+0x1c))" "$((0xa056f604))" widget_node) || { echo WIDGET_ABSENT; return 0; }
    w=$(word "$((wn+0x10))" data) || return 0
    [ "$w" != 0 ] || return 0
    v=$(word "$w" data) || return 0
    printf 'WIDGET addr=0x%08x vptr=0x%08x\n' "$w" "$v"
    [ "$v" = "$((0x150b6000+0x8d5498))" ] || { echo WIDGET_TYPE_UNKNOWN; return 0; }
    # All sampled offsets must belong to one ordinary mapping covering the object.
    object_range "$w" "$((0x181b8))" || { echo WIDGET_RANGE; return 0; }
    [ "$(word "$((wn+8))" data)" = "$((0xa056f604))" ] &&
    [ "$(word "$((wn+0x10))" data)" = "$w" ] &&
    [ "$(word "$w" data)" = "$v" ] || { echo WIDGET_CHANGED; return 0; }
    capture "$w" 4 data widget_vptr || return 0
    capture "$((w+0x1b8))" 44 data widget_counts || return 0
    capture "$((w+0x18194))" 28 data widget_tail || return 0
    for i in 0 1 2 3 4 5 6; do
        [ "$(uptime_sec)" -lt "$deadline" ] &&
        [ "$(word "$w" data)" = "$v" ] || { echo WIDGET_TIME_OR_ID; return 0; }
        capture "$((w+0xb80+i*0x220))" 4 data "icon_$i" || return 0
        capture "$((w+0x1a60+i*0x220))" 4 data "bar_$i" || return 0
    done
    echo WIDGET_MATCH_READONLY
}
registry() {
    local lid=$1 rp n
    rp=$(word "$((0x078cb16c))" data) || return 0
    printf 'LAYOUTER_KEY 0x%08x\n' "$lid"
    [ "$rp" != 0 ] || return 0
    capture "$rp" 64 data registry_buckets || return 0
    n=$(lookup "$rp" "$lid" layouter) || { echo LAYOUTER_ABSENT; return 0; }
    capture "$((n+0x14))" 64 data group_buckets || return 0
    if [ "$lid" = "$((0xaadca2c7))" ]; then
        group_probe "$((0xdfdc8ddd))" "$((0x150b6000+0x87af98))" "$n"
        group_probe "$((0xc4b7be6c))" "$((0x150b6000+0x87b1a8))" "$n"
    else
        group_probe "$((0xfd4809cb))" "$((0x150b6000+0x88d440))" "$n"
    fi
}
case "$1" in
    CHECK) precheck; exit 0;;
    BATCH) ;;
    *) stop MODE;;
esac
begin=$(uptime_sec)
precheck
: > "$T.raw"
echo STATE SERVICE
capture "$((0x078cb16c))" 4 data registry_ptr || stop ANCHOR
echo WAIT_MENU
wait_until 35
echo STATE MENU
cat /proc/uptime
deadline=$((begin+115))
registry "$((0xaadca2c7))"
registry "$((0x5c239777))"
[ "$(uptime_sec)" -lt "$deadline" ] || echo LOOKUP_TIME_LIMIT
echo E5_END
ls -l "$T.raw"
