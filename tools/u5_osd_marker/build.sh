#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:?output-directory}
mkdir -p "$out"
cc=${CC:-/opt/homebrew/opt/llvm/bin/clang}
lld=${LD:-/opt/homebrew/opt/lld/bin/ld.lld}
"$cc" --target=arm-linux-gnueabi -march=armv7-a -marm -Os -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-pic -I "$src" -c "$src/marker.c" -o "$out/marker.o"
"$cc" --target=arm-linux-gnueabi -march=armv7-a -marm -c "$src/start.S" -o "$out/start.o"
"$lld" -static -e _start "$out/start.o" "$out/marker.o" -o "$out/a7m3_u5_osd_marker.elf"
shasum -a 256 "$out/a7m3_u5_osd_marker.elf"
