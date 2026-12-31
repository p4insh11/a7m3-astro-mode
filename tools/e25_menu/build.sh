#!/bin/sh
set -eu
out="${1:?output directory}"
libs="${2:?root lib directory}"
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
case "$libs" in /*) ;; *) libs="$PWD/$libs" ;; esac
script_dir=$(cd "$(dirname "$0")" && pwd)
bulb_dir="${E25_BULB_DIR:-$script_dir/../../../work/a7m3-403/r4_bulb14}"
lim28_dir="${E25_LIM28_DIR-$script_dir/../../tests/lim28_kmod}"
case "$bulb_dir" in /*) ;; *) bulb_dir="$PWD/$bulb_dir";; esac
case "$lim28_dir" in ""|/*) ;; *) lim28_dir="$PWD/$lim28_dir";; esac
cd "$script_dir"
(
    cd "$bulb_dir"
    shasum -a 256 -c <<'SUMS'
8b159d5d893492adb3ebe0341d1b662baad245a58eaeef9c19b2f9b2c221a1cf  a7m3_bulb14_on.ko
53e05fe9f3fab489bcd1557ce6f3298f2084edf8aae19ddcfd802780064a2ac3  a7m3_bulb14_off.ko
SUMS
)
set -- "-DE25_BULB_ON=\"$bulb_dir/a7m3_bulb14_on.ko\"" "-DE25_BULB_OFF=\"$bulb_dir/a7m3_bulb14_off.ko\""
if [ -n "$lim28_dir" ] && { [ -e "$lim28_dir/a7m3_lim28_on.ko" ] || [ -e "$lim28_dir/a7m3_lim28_off.ko" ]; }; then
    (
        cd "$lim28_dir"
        shasum -a 256 -c <<'SUMS'
443b6b951be68c958e6662c829dbd8b3d9c954fe2947d26079c346f45ec4b7a7  a7m3_lim28_on.ko
8b5d4834f62b331f42b2c90ca3e162d7e377fdcf9244b7b518e5fa55856e4ea3  a7m3_lim28_off.ko
SUMS
    ) || { echo 'E25_STOP_LIM28_ASSET_PAIR' >&2; exit 1; }
    set -- "$@" "-DE25_LIM28_ON=\"$lim28_dir/a7m3_lim28_on.ko\"" "-DE25_LIM28_OFF=\"$lim28_dir/a7m3_lim28_off.ko\""
fi
mkdir -p "$out"
clang="${ARM_CLANG:-/opt/homebrew/opt/llvm/bin/clang}"
ld="${ARM_LD:-/opt/homebrew/opt/lld/bin/ld.lld}"
common="--target=arm-linux-gnueabi -march=armv7-a -mfloat-abi=soft -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-jump-tables -fno-pic -fno-pie -Os -Wall -Wextra -Werror"
"$clang" $common -mthumb -c installer.c -o "$out/installer.o"
"$clang" $common -mthumb -Oz -fomit-frame-pointer -c preview.c -o "$out/preview.o"
"$clang" $common -mthumb -Oz -fomit-frame-pointer -c icon_code.c -o "$out/icon_code.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c entry.S -o "$out/entry.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c end.S -o "$out/end.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c icon_start.S -o "$out/icon_start.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c icon_end.S -o "$out/icon_end.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c ../e10_menu_runtime/start.S -o "$out/start.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm "$@" -c assets.S -o "$out/assets.o"
"$ld" -m armelf_linux_eabi --hash-style=sysv -z noexecstack -z now -z max-page-size=32768 --dynamic-linker /lib/ld-linux.so.3 -e _start --no-undefined --allow-shlib-undefined -o "$out/e25_preview.elf" "$out/start.o" "$out/entry.o" "$out/preview.o" "$out/end.o" "$out/installer.o" "$out/assets.o" "$out/icon_start.o" "$out/icon_code.o" "$out/icon_end.o" "$libs/libc-2.11.2.so"
