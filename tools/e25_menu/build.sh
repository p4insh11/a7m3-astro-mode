#!/bin/sh
set -eu
out="${1:?output directory}"
libs="${2:?root lib directory}"
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
case "$libs" in /*) ;; *) libs="$PWD/$libs" ;; esac
cd "$(dirname "$0")"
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
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c icon_texture.S -o "$out/icon_texture.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c ../e10_menu_runtime/start.S -o "$out/start.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c assets.S -o "$out/assets.o"
"$ld" -m armelf_linux_eabi --hash-style=sysv -z noexecstack -z now -z max-page-size=32768 --dynamic-linker /lib/ld-linux.so.3 -e _start --no-undefined --allow-shlib-undefined -o "$out/e25_preview.elf" "$out/start.o" "$out/entry.o" "$out/preview.o" "$out/end.o" "$out/installer.o" "$out/assets.o" "$out/icon_start.o" "$out/icon_code.o" "$out/icon_end.o" "$out/icon_texture.o" "$libs/libc-2.11.2.so"
