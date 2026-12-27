#!/bin/sh
# E8 nested LayoutMaster widget lookup. No camera memory writes or MMIO.
B=/bin/busybox
P=/proc/163
T=/tmp_network/e8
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
    [ "$a" -ge 90112 ] && [ "$n" -ge 4 ] && { [ "$n" -le 128 ] || [ "$n" -eq 7076 ]; } &&
    [ "$a" -lt 805306368 ] && [ "$((a+n))" -le 805306368 ] || return 1
    while read -r range perm off dev inode path; do
        case "${range%-*}:${range#*-}" in [89a-fA-F]*:*|*:[89a-fA-F]*) continue;; esac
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
        case "${range%-*}:${range#*-}" in [89a-fA-F]*:*|*:[89a-fA-F]*) continue;; esac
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
    sig "$((0x150b6000+0x20f3c0))" vu '\006\113\200\265\231\102\000\257\005\113\002\320\231\102\003\321' &&
    sig "$((0x65d8000+0x5b9ddc))" obj '\204\260\002\106\002\257\013\106\000\365\246\160\071\035\000\221' || stop MASTER_SIGNATURE
    [ "$(word "$((0x150b6000+0x21d2a8))" vu)" = "$((0xaadca2c7))" ] &&
    [ "$(word "$((0x150b6000+0x20f3b0))" vu)" = "$((0xdfdc8ddd))" ] &&
    [ "$(word "$((0x150b6000+0x20f3dc))" vu)" = "$((0xa056f604))" ] &&
    [ "$(word "$((0x150b6000+0x20f3e0))" vu)" = "$((0xd10c3927))" ] &&
    [ "$(word "$((0x150b6000+0x20f3e4))" vu)" = "$((0x984516c0))" ] || stop IDS
    [ "$(word "$((0x65d8000+0x12740f4))" obj)" = "$((0x078cb16c))" ] || stop GOT
    [ "$(word "$((0x65d8000+0x1248210))" obj)" = "$((0x65d8000+0x5b9be1))" ] &&
    [ "$(word "$((0x65d8000+0x1248214))" obj)" = "$((0x65d8000+0x5b9c0d))" ] || stop MASTER_VTABLE
    sig "$((0x150b6000+0x30a370))" vu '\002\113\000\040\200\265\000\257\023\140\200\275\300\026\105\230' || stop INNER_SIGNATURE
    [ "$(word "$((0x150b6000+0x30a11c))" vu)" = "$((0x5c239777))" ] &&
    [ "$(word "$((0x150b6000+0x30a360))" vu)" = "$((0x7f3ae7ef))" ] &&
    [ "$(word "$((0x150b6000+0x30a37c))" vu)" = "$((0x984516c0))" ] || stop INNER_IDS
    sig "$((0x150b6000+0x58308c))" vu '\000\365\300\063\003\365\324\163\260\265\004\106\032\170\000\257' || stop LAYOUT_SIGNATURE
    sig "$((0x150b6000+0x790de4))" vu '\000\000\000\000\000\000\000\000\000\000\000\000\154\002\134\001' || stop LAYOUT_SIGNATURE
    sig "$((0x150b6000+0x790e64))" vu '\000\000\000\000\000\000\000\000\000\000\001\000\000\140\007\002' || stop LAYOUT_SIGNATURE
    sig "$((0x150b6000+0x790b28))" vu '\104\313\005\002\104\313\005\002\104\313\005\002\104\313\005\002' || stop LAYOUT_SIGNATURE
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
        # One validated 16-byte snapshot, decode its local copy.
        readpart "$p" 16 data "$T.node" || return 1
        $B dd if="$T.node" of="$T.key" bs=4 skip=2 count=1 2>/dev/null || return 1
        $B dd if="$T.node" of="$T.next" bs=4 skip=3 count=1 2>/dev/null || return 1
        k=$(decode "$T.key") || return 1
        next=$(decode "$T.next") || return 1
        [ "$((k & 15))" -eq "$((key & 15))" ] || return 1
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
# Return the live Layout after validating either exact Layout or LayoutProxy.
layout_of() {
    local p=$1 v l
    v=$(word "$p" data) || return 1
    if [ "$v" = "$((0x65d8000+0x1247fa0))" ]; then
        [ "$(word "$((v+0x38))" obj)" = "$((0x65d8000+0x5b7909))" ] || return 1
        capture "$((p+0x1a8))" 16 data proxy_fields >&2 || return 1
        l=$(word "$((p+0x1a8))" data) || return 1
    elif [ "$v" = "$((0x65d8000+0x1247ef8))" ]; then l=$p
    else return 1
    fi
    [ "$l" != 0 ] && [ "$(word "$l" data)" = "$((0x65d8000+0x1247ef8))" ] &&
    [ "$(word "$((0x65d8000+0x1247ef8+0x38))" obj)" = "$((0x65d8000+0x5b7409))" ] || return 1
    object_range "$l" "$((0x1a8))" || return 1
    echo "$l"
}
sample_widget() {
    local wn=$1 w v i
    w=$(word "$((wn+0x10))" data) || return 1
    [ "$w" != 0 ] || return 1
    v=$(word "$w" data) || return 1
    printf 'WIDGET addr=0x%08x vptr=0x%08x\n' "$w" "$v"
    [ "$v" = "$((0x150b6000+0x8d5498))" ] || { echo WIDGET_TYPE_UNKNOWN; return 1; }
    object_range "$w" "$((0x181b8))" || { echo WIDGET_RANGE; return 1; }
    [ "$(word "$((wn+8))" data)" = "$((0xa056f604))" ] &&
    [ "$(word "$((wn+0x10))" data)" = "$w" ] &&
    [ "$(word "$w" data)" = "$v" ] || { echo WIDGET_CHANGED; return 1; }
    capture "$w" 4 data widget_vptr || return 1
    capture "$((w+0x1b8))" 44 data widget_counts || return 1
    capture "$((w+0x18194))" 28 data widget_tail || return 1
    [ "$(word "$((w+0x181ac))" data)" = "$((0x150b6000+0xa673dc))" ] || { echo ROOT_POINTER_MISMATCH; return 1; }
    capture "$((0x150b6000+0xa673dc))" 40 data root_node || return 1
    capture "$((0x150b6000+0x8f311c))" 24 vu root_children || return 1
    # Only actual, fully validated PAS_MenuListTab extent.
    capture "$((w+0xb80))" 7076 data icon_groups || return 1
    [ "$(word "$((wn+0x10))" data)" = "$w" ] &&
    [ "$(word "$w" data)" = "$v" ] &&
    [ "$(word "$((w+0x181ac))" data)" = "$((0x150b6000+0xa673dc))" ] || { echo WIDGET_CHANGED; return 1; }
    capture "$((w+0x1b8))" 44 data widget_counts_final || return 1
    echo WIDGET_MATCH_READONLY
}
registry() {
    local rp layouter group l c ct mn master mv lid gid nl ng inner ic iv wn
    rp=$(word "$((0x078cb16c))" data) || return 1
    [ "$rp" != 0 ] || return 1
    capture "$rp" 64 data registry_buckets || return 1
    layouter=$(lookup "$rp" "$((0xaadca2c7))" layouter) || { echo LAYOUTER_ABSENT; return 1; }
    capture "$((layouter+0x14))" 64 data group_buckets || return 1
    group=$(lookup "$((layouter+0x14))" "$((0xdfdc8ddd))" group) || { echo GROUP_ABSENT; return 1; }
    l=$(layout_of "$group") || { echo OUTER_LAYOUT_UNKNOWN; return 1; }
    capture "$l" 32 data layout_header || return 1
    c=$(word "$((l+0x18))" data) || return 1
    ct=$(word "$c" data) || return 1
    [ "$ct" = "$((0x150b6000+0x87af98))" ] &&
    [ "$(word "$((ct+0x8c))" vu)" = "$((0x150b6000+0x20f3c1))" ] || { echo OUTER_CONVERTER_UNKNOWN; return 1; }
    capture "$((l+0x1c))" 64 data widget_buckets || return 1
    # For this exact converter, widget A056F604 maps to master D10C3927,
    # not the sentinel. See Thumb branch 20f3c8 -> 20f3d2.
    mn=$(lookup "$((l+0x1c))" "$((0xd10c3927))" master_node) || { echo MASTER_ABSENT; return 1; }
    master=$(word "$((mn+0x10))" data) || return 1
    mv=$(word "$master" data) || return 1
    printf 'MASTER addr=0x%08x vptr=0x%08x\n' "$master" "$mv"
    [ "$mv" = "$((0x65d8000+0x1248210))" ] || { echo MASTER_TYPE_UNKNOWN; return 1; }
    object_range "$master" "$((0x18c))" || { echo MASTER_RANGE; return 1; }
    capture "$((master+0x13c))" 16 data master_ids || return 1
    lid=$(word "$((master+0x13c))" data) || return 1
    gid=$(word "$((master+0x140))" data) || return 1
    printf 'NESTED_KEYS layouter=0x%08x group=0x%08x\n' "$lid" "$gid"
    [ "$lid" = "$((0x5c239777))" ] && [ "$gid" = "$((0x7f3ae7ef))" ] || { echo NESTED_IDS_UNEXPECTED; return 1; }
    capture "$((master+0x14c))" 64 data master_buckets || return 1
    nl=$(lookup "$((master+0x14c))" "$lid" nested_layouter) || { echo NESTED_LAYOUTER_ABSENT; return 1; }
    capture "$((nl+0x14))" 64 data nested_group_buckets || return 1
    ng=$(lookup "$((nl+0x14))" "$gid" nested_group) || { echo NESTED_GROUP_ABSENT; return 1; }
    inner=$(layout_of "$ng") || { echo NESTED_LAYOUT_UNKNOWN; return 1; }
    capture "$inner" 32 data nested_layout_header || return 1
    ic=$(word "$((inner+0x18))" data) || return 1
    iv=$(word "$ic" data) || return 1
    printf 'NESTED_CONVERTER addr=0x%08x vptr=0x%08x\n' "$ic" "$iv"
    [ "$iv" = "$((0x150b6000+0x896260))" ] || { echo NESTED_CONVERTER_UNKNOWN; return 1; }
    capture "$((iv+0x8c))" 4 vu nested_getter || return 1
    [ "$(word "$((iv+0x8c))" vu)" = "$((0x150b6000+0x30a371))" ] || { echo NESTED_GETTER_UNKNOWN; return 1; }
    # Only capture exact live ID and exact PAS_MenuListTab class; do not invoke getter.
    capture "$((inner+0x1c))" 64 data nested_widget_buckets || return 1
    wn=$(lookup "$((inner+0x1c))" "$((0xa056f604))" widget_node) || { echo NESTED_WIDGET_ABSENT; return 1; }
    # Confirm master linkage is still current, not cached before a UI change.
    [ "$(word "$((mn+0x10))" data)" = "$master" ] &&
    [ "$(word "$master" data)" = "$mv" ] &&
    [ "$(word "$((master+0x13c))" data)" = "$lid" ] &&
    [ "$(word "$((master+0x140))" data)" = "$gid" ] || { echo MASTER_CHANGED; return 1; }
    sample_widget "$wn"
}
case "$1" in
    CHECK) precheck; exit 0;;
    READ|BATCH) ;;
    *) stop MODE;;
esac
begin=$(uptime_sec)
precheck
: > "$T.raw"
echo STATE SERVICE
capture "$((0x078cb16c))" 4 data registry_ptr || stop ANCHOR
if [ "$1" = BATCH ]; then
    echo WAIT_MENU
    # Start the handoff window after precheck, not before it.
    begin=$(uptime_sec)
    echo WAIT_MENU_READY
    wait_until 30
    echo STATE MENU
    deadline=$(($(uptime_sec)+155))
else
    echo STATE SERVICE_LOOKUP
    deadline=$(($(uptime_sec)+55))
fi
cat /proc/uptime
if registry; then echo E8_TARGET_FOUND
elif [ "$(uptime_sec)" -ge "$deadline" ]; then echo E8_PARTIAL_TIMEOUT
else echo E8_PARTIAL; fi
[ "$(uptime_sec)" -lt "$deadline" ] || echo LOOKUP_TIME_LIMIT
echo E8_END
ls -l "$T.raw"
