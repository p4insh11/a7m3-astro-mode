#!/bin/sh
# E1: bounded read-only snapshots of identified native menu data, ILCE-7M3 4.03.
# No writes to process or device memory, no pointer traversal; tmpfs outputs only.
T=/tmp_network/e1
P=/proc/163
BB=/bin/busybox
label=$1
if [ "$label" = BATCH ] || [ "$label" = COLD ]; then
    trap '' HUP
    if [ ! -s "$T.raw" ] || [ ! -s /tmp_network/u16_fast_ui.sh ]; then
        echo STOP_BATCH_PREREQUISITE; exit 1
    fi
    if [ "$label" = COLD ]; then
        # Fresh U13 validation: expected physical signature, then 3 observed live panel states.
        U=/tmp_network/u13
        printf '\372\261\043\170\001\053\012\320\002\323\002\053' > "$U.expected"
        printf '\001' > "$U.lcd"; printf '\002' > "$U.evf"
        : > "$U.log"
        u13sig() {
            $BB dd if=/dev/mem of="$U.sig" bs=4 skip=14344189 count=3 2>/dev/null &&
            $BB cmp -s "$U.sig" "$U.expected"
        }
        u13sample() {
            u13sig && $BB dd if=/dev/mem of="$U.state" bs=1 skip=73733469 count=1 2>/dev/null &&
            $BB cmp -s "$U.state" "$U.$2" && echo "$1 $2"
        }
        u13sig || { echo STOP_U13_SIGNATURE; exit 1; }
        echo U13_START; cat /proc/uptime
        ( $BB sleep 30; u13sample LCD1 lcd && $BB sleep 20 &&
          u13sample EVF evf && $BB sleep 20 && u13sample LCD2 lcd && echo U13_END ) > "$U.log" 2>&1
    fi
    if [ ! -s /tmp_network/u13.sig ] || ! $BB grep -q '^U13_END$' /tmp_network/u13.log; then
        echo STOP_BATCH_PREREQUISITE; exit 1
    fi
    # SERVICE was sampled immediately beforehand. No other experiment may be active.
    $BB sh /tmp_network/u16_fast_ui.sh </dev/null >/tmp_network/u19.log 2>&1 &
    ui_pid=$!
    echo U19_STARTED; cat /proc/uptime
    $BB sleep 50
    $BB sh "$0" MENU || echo E1_MENU_FAILED
    $BB sleep 25
    $BB sh "$0" PLAYBACK || echo E1_PLAYBACK_FAILED
    wait "$ui_pid"; ui_rc=$?
    echo "U19_EXIT $ui_rc"
    $BB sh "$0" FINAL || echo E1_FINAL_FAILED
    echo E1_BATCH_END
    exit "$ui_rc"
fi
case "$label" in SERVICE|MENU|PLAYBACK|FINAL) ;; *) echo STOP_LABEL; exit 1;; esac
[ "$(cat "$P/comm" 2>/dev/null)" = im.elf ] || { echo STOP_PROCESS; exit 1; }
base_for() {
    while read -r range perm off dev inode path; do
        if [ "$perm" = r-xp ] && [ "$off" = 00000000 ] && [ "$path" = "$1" ]; then
            echo "0x${range%-*}"; return 0
        fi
    done < "$P/maps"
    return 1
}
vu=$(base_for /usr/lib/viewUnified2.so) || { echo STOP_VU_MAP; exit 1; }
obj=$(base_for /usr/lib/libObj.so) || { echo STOP_OBJ_MAP; exit 1; }
echo "E1_BEGIN $label vu=$vu obj=$obj"; cat /proc/uptime
$BB grep -E 'viewUnified2.so|libObj.so' "$P/maps"
map_ok() {
    # Validated file region or the adjacent exact ELF BSS start; no /dev mappings.
    a=$1; end=$((a+$2)); kind=$3
    while read -r range perm off dev inode path; do
        lo=$((0x${range%-*})); hi=$((0x${range#*-}))
        [ "$a" -ge "$lo" ] && [ "$end" -le "$hi" ] || continue
        case "$kind:$perm:$path" in
            vu:r-xp:/usr/lib/viewUnified2.so|vu:rw-p:/usr/lib/viewUnified2.so|vu:r--p:/usr/lib/viewUnified2.so) return 0;;
            obj:r-xp:/usr/lib/libObj.so|obj:rw-p:/usr/lib/libObj.so|obj:r--p:/usr/lib/libObj.so) return 0;;
            bss:rw-p:) [ "$lo" -eq "$((vu+0xa62000))" ] && [ "$off" = 00000000 ] && [ "$dev" = 00:00 ] && [ "$inode" = 0 ] && return 0;;
        esac
        return 1
    done < "$P/maps"
    return 1
}
readpart() {
    addr=$1; len=$2; kind=$3; dest=$4
    [ "$((addr%4))" = 0 ] && [ "$((len%4))" = 0 ] &&
    map_ok "$addr" "$len" "$kind" &&
    $BB dd if="$P/mem" of="$dest" bs=4 skip="$((addr/4))" count="$((len/4))" 2>/dev/null
}
signature() {
    readpart "$1" 16 "$2" "$T.sig" && $BB cmp -s "$T.sig" "$3"
}
printf '\260\265\000\257\007\114\005\106\377\367\354\377\006\113\174\104' > "$T.ctor"
printf '\370\265\000\257\020\114\021\113\174\104\346\130\063\150\023\360' > "$T.mgr"
printf '\000\365\300\063\003\365\324\163\260\265\004\106\032\170\000\257' > "$T.layout"
printf '\220\265\203\260\000\257\004\106\070\106\352\367\143\370\040\106' > "$T.text"
signature "$((vu+0x2f2738))" vu "$T.ctor" &&
signature "$((vu+0x161950))" vu "$T.mgr" &&
signature "$((vu+0x58308c))" vu "$T.layout" &&
signature "$((obj+0x5f5310))" obj "$T.text" || { echo STOP_SIGNATURE; exit 1; }
echo SIGNATURES_OK
# All regions fixed from offline ELF evidence; no runtime pointers are followed.
: > "$T.chunk"
add() {
    readpart "$1" "$2" "$3" "$T.part" || { echo "STOP_REGION $4"; return 1; }
    set -- "$1" "$2" "$3" "$4" $(ls -l "$T.part")
    [ "$9" = "$2" ] || { echo "STOP_SHORT $4"; return 1; }
    cat "$T.part" >> "$T.chunk" || return 1
    echo "REGION $4 bytes=$2"
}
add "$((vu+0xa61c14))" 8 vu manager_guard_vptr &&
add "$((vu+0x87f718))" 112 vu manager_vtable &&
add "$((vu+0x8d5490))" 520 vu tab_vtable &&
add "$((vu+0x8e4d88))" 4 vu list_popup_got &&
add "$((obj+0x126b4ec))" 4 obj text_got &&
add "$((vu+0xa63000))" 57344 bss menu_nodes &&
add "$((vu+0x8f2000))" 36864 vu menu_child_arrays || exit 1
# Exact same executable signatures rechecked after bounded snapshot.
[ "$(base_for /usr/lib/viewUnified2.so)" = "$vu" ] &&
[ "$(base_for /usr/lib/libObj.so)" = "$obj" ] &&
signature "$((vu+0x161950))" vu "$T.mgr" || { echo STOP_MAP_MOVED; exit 1; }
if [ "$label" = SERVICE ]; then : > "$T.raw"; fi
cat "$T.chunk" >> "$T.raw" || { echo STOP_APPEND; exit 1; }
echo "E1_END $label"
ls -l "$T.chunk" "$T.raw"
